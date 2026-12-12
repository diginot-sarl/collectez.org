"""Staff-only backoffice with native Django model permissions."""
from django.db import transaction
from django.db.models import Q, Count, Sum, F
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_POST
from rest_framework import serializers
from .account_views import auth_required, parse, rate_limit
from .personal_views import page_result
from .models import User, Organization, Campaign, Payment, PaymentIntent, PlatformAudit

PERMISSIONS={"users":"core.view_user","organizations":"core.view_organization","campaigns":"core.view_campaign","payments":"core.view_payment","sandbox":"core.view_paymentintent","audit":"core.view_platformaudit","categories":"core.view_campaigntype","support":"core.view_supportcase"}

def capabilities(user):
    if not user.is_authenticated or not user.is_active or not user.is_staff:
        return []
    return [key for key,perm in PERMISSIONS.items() if user.has_perm(perm)]

def denied(request,section=None):
    error=auth_required(request)
    if error is not None:
        return error
    allowed=capabilities(request.user)
    if not allowed or (section and section not in allowed):
        return JsonResponse({"detail":"Accès administrateur non autorisé."},status=403)
    return None

def user_row(user,actor):
    return {"id":user.pk,"email":user.email,"first_name":user.first_name,"last_name":user.last_name,
        "is_active":user.is_active,"is_staff":user.is_staff,"is_superuser":user.is_superuser,
        "email_verified":bool(user.email_verified_at),"date_joined":user.date_joined.isoformat(),
        "can_change_status":actor.has_perm("core.change_user") and user.pk!=actor.pk and not user.is_staff and not user.is_superuser}

@never_cache
@require_GET
def session(request):
    error=denied(request)
    if error is not None:
        return error
    return JsonResponse({"name":request.user.get_full_name() or request.user.email,
        "sections":capabilities(request.user)})

@never_cache
@require_GET
def dashboard(request):
    error=denied(request)
    if error is not None:
        return error
    allowed=capabilities(request.user)
    data={}
    if "users" in allowed:
        data["users"]={"total":User.objects.count(),"active":User.objects.filter(is_active=True).count(),
            "verified":User.objects.filter(email_verified_at__isnull=False).count()}
    if "organizations" in allowed:
        data["organizations"]={"total":Organization.objects.count()}
    if "campaigns" in allowed:
        data["campaigns"]={"total":Campaign.objects.exclude(status=Campaign.Status.DISCARDED).count(),
            "published":Campaign.objects.filter(status=Campaign.Status.PUBLISHED).count(),
            "draft":Campaign.objects.filter(status=Campaign.Status.DRAFT).count(),
            "closed":Campaign.objects.filter(status=Campaign.Status.CLOSED).count(),"suspended":Campaign.objects.filter(status=Campaign.Status.SUSPENDED).count()}
    if "payments" in allowed:
        payments=Payment.objects.filter(status=Payment.Status.CONFIRMED,currency=F("contributor__campaign__currency"))
        data["payments"]={"confirmed":payments.count(),"currencies":[{"currency":currency,"amount":format(payments.filter(currency=currency).aggregate(total=Sum("amount"))["total"] or 0,".2f")} for currency in ("USD","CDF")]}
    if "sandbox" in allowed:
        data["sandbox"]={"total":PaymentIntent.objects.filter(environment="uat").count(),"confirmed":PaymentIntent.objects.filter(environment="uat",state=PaymentIntent.State.SUCCEEDED).count()}
    return JsonResponse(data)

@never_cache
@require_GET
def users(request):
    error=denied(request,"users")
    if error is not None:
        return error
    qs=User.objects.all()
    q=request.GET.get("q","").strip()[:160]
    if q:
        qs=qs.filter(Q(email__icontains=q)|Q(first_name__icontains=q)|Q(last_name__icontains=q))
    status=request.GET.get("status","")
    if status=="active":
        qs=qs.filter(is_active=True)
    elif status=="suspended":
        qs=qs.filter(is_active=False)
    elif status=="unverified":
        qs=qs.filter(email_verified_at__isnull=True)
    return page_result(request,qs.order_by("-date_joined","-pk"),lambda u:user_row(u,request.user))

@never_cache
@require_GET
def organizations(request):
    error=denied(request,"organizations")
    if error is not None:
        return error
    qs=Organization.objects.annotate(member_count=Count("memberships",distinct=True),campaign_count=Count("campaign",filter=~Q(campaign__status=Campaign.Status.DISCARDED),distinct=True))
    q=request.GET.get("q","").strip()[:160]
    if q:
        qs=qs.filter(Q(name__icontains=q)|Q(handle__icontains=q))
    return page_result(request,qs.order_by("-created_at","-pk"),lambda o:{"id":o.pk,"name":o.name,"handle":o.handle,"member_count":o.member_count,"campaign_count":o.campaign_count,"created_at":o.created_at.isoformat()})

class AccountStatus(serializers.Serializer):
    active=serializers.BooleanField()
    reason=serializers.CharField(min_length=5,max_length=500)

@never_cache
@csrf_protect
@require_POST
def account_status(request,pk):
    error=denied(request,"users")
    if error is not None:
        return error
    if not request.user.has_perm("core.change_user"):
        return JsonResponse({"detail":"Modification non autorisée."},status=403)
    blocked=rate_limit(request,"backoffice-account-status",30)
    if blocked is not None:
        return blocked
    data,error=parse(request,AccountStatus)
    if error is not None:
        return error
    with transaction.atomic():
        rows={u.pk:u for u in User.objects.select_for_update().filter(pk__in=[request.user.pk,pk]).order_by("pk")}
        actor=rows.get(request.user.pk)
        target=rows.get(pk)
        if not actor or not actor.is_active or not actor.is_staff or not actor.has_perms(["core.view_user","core.change_user"]):
            return JsonResponse({"detail":"Modification non autorisée."},status=403)
        if not target:
            return JsonResponse({"detail":"Compte introuvable."},status=404)
        if target.pk==actor.pk or target.is_staff or target.is_superuser:
            return JsonResponse({"detail":"Les comptes administrateurs sont protégés."},status=403)
        if target.is_active!=data["active"]:
            target.is_active=data["active"]
            target.session_version+=1
            target.save(update_fields=["is_active","session_version"])
            PlatformAudit.objects.create(actor=actor,action="user_reactivated" if target.is_active else "user_suspended",target_type="user",target_id=str(target.pk),reason=data["reason"])
        return JsonResponse(user_row(target,actor))

@never_cache
@require_GET
def audit(request):
    error=denied(request,"audit")
    if error is not None:
        return error
    qs=PlatformAudit.objects.select_related("actor")
    return page_result(request,qs,lambda e:{"id":e.pk,"actor":e.actor.get_full_name() or e.actor.email if e.actor else "Compte supprimé",
        "action":e.action,"target_type":e.target_type,"target_id":e.target_id,"reason":e.reason,"created_at":e.created_at.isoformat()})
