"""Private support cases; no financial mutations or payout instructions."""
from django.db import transaction,IntegrityError
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods,require_POST,require_GET
from rest_framework import serializers
from .models import SupportCase,Campaign,Payment,PlatformAudit,Notification
from .account_views import auth_required,parse,rate_limit
from .organization_views import verified
from .personal_views import page_result
from .backoffice_views import denied
from .notification_service import enqueue

def fail(text,status=400):
    return JsonResponse({"detail":text},status=status)

class CaseInput(serializers.Serializer):
    kind=serializers.ChoiceField(choices=SupportCase.Kind.values)
    campaign_slug=serializers.SlugField(max_length=180,required=False)
    code=serializers.RegexField(r"^[1-9][0-9]{9}$",required=False)
    description=serializers.CharField(min_length=10,max_length=2000)

class ReviewInput(serializers.Serializer):
    state=serializers.ChoiceField(choices=["review","closed"])
    resolution=serializers.CharField(min_length=5,max_length=500)

def row(c,staff=False):
    data={"reference":str(c.reference),"kind":c.kind,"state":c.state,"campaign":c.campaign.title,
        "code":c.payment.contribution_code if c.payment_id else None,"description":c.description,"resolution":c.resolution,
        "created_at":c.created_at.isoformat(),"updated_at":c.updated_at.isoformat()}
    if staff:
        data["requester_email"]=c.requester.email
        data["payment_status"]=c.payment.status if c.payment_id else None
    return data

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def cases(request):
    error=auth_required(request)
    if error is not None:return error
    qs=SupportCase.objects.filter(requester=request.user).select_related("campaign","payment").order_by("-created_at","-pk")
    if request.method=="GET":return page_result(request,qs,row)
    error=verified(request)
    if error is not None:return error
    error=rate_limit(request,"support-case",10)
    if error is not None:return error
    data,error=parse(request,CaseInput,max_bytes=16384)
    if error is not None:return error
    try:
        with transaction.atomic():
            if data["kind"]=="report":
                campaign=get_object_or_404(Campaign,slug=data.get("campaign_slug"),status=Campaign.Status.PUBLISHED)
                payment=None
            else:
                # Numeric code is a lookup reference, NEVER a proof of ownership.
                payment=Payment.objects.select_related("contributor__campaign").filter(contribution_code=data.get("code"),contributor__user=request.user).first()
                if not payment:return fail("Contribution introuvable.",404)
                if data["kind"]=="refund" and payment.status!=Payment.Status.CONFIRMED:
                    return fail("Une contribution confirmée est requise.",409)
                campaign=payment.contributor.campaign
            case=SupportCase.objects.create(requester=request.user,campaign=campaign,payment=payment,kind=data["kind"],description=data["description"])
            enqueue(request.user.pk,f"case:{case.pk}:open","Votre demande d’assistance a été enregistrée. Consultez votre espace personnel.")
    except IntegrityError:
        return fail("Une demande de ce type est déjà ouverte.",409)
    return JsonResponse(row(case),status=201)

@never_cache
@require_GET
def staff_cases(request):
    error=denied(request,"support")
    if error is not None:return error
    qs=SupportCase.objects.select_related("campaign","payment","requester")
    status=request.GET.get("state")
    if status in SupportCase.State.values:qs=qs.filter(state=status)
    kind=request.GET.get("kind")
    if kind in SupportCase.Kind.values:qs=qs.filter(kind=kind)
    code=request.GET.get("code","").strip()
    if code:qs=qs.filter(payment__contribution_code=code)
    return page_result(request,qs.order_by("-created_at","-pk"),lambda c:row(c,True))

@never_cache
@csrf_protect
@require_POST
def review(request,reference):
    error=denied(request,"support")
    if error is not None:return error
    if not request.user.has_perm("core.change_supportcase"):return fail("Action non autorisée.",403)
    data,error=parse(request,ReviewInput)
    if error is not None:return error
    with transaction.atomic():
        c=get_object_or_404(SupportCase.objects.select_for_update(),reference=reference)
        if c.state=="closed":return fail("Dossier clôturé.",409)
        if c.state==data["state"] and c.resolution==data["resolution"]:return JsonResponse(row(c,True))
        c.state=data["state"]
        c.resolution=data["resolution"]
        c.save(update_fields=["state","resolution","updated_at"])
        event=PlatformAudit.objects.create(actor=request.user,action="support_"+c.state,target_type="supportcase",target_id=str(c.pk),reason="Traitement administratif du dossier")
        enqueue(c.requester_id,f"case:{c.pk}:audit:{event.pk}","Votre demande d’assistance a été mise à jour. Consultez le dossier dans votre espace personnel.")
        return JsonResponse(row(c,True))

@never_cache
@require_GET
def notifications(request):
    error=auth_required(request)
    if error is not None:return error
    qs=Notification.objects.filter(user=request.user).order_by("-created_at","-pk")
    import json
    response=page_result(request,qs,lambda n:{"id":n.pk,"text":n.text,"read_at":n.read_at.isoformat() if n.read_at else None,"created_at":n.created_at.isoformat()})
    return JsonResponse({**json.loads(response.content),"unread":qs.filter(read_at__isnull=True).count()})

@never_cache
@csrf_protect
@require_POST
def read(request):
    error=auth_required(request)
    if error is not None:return error
    class ReadInput(serializers.Serializer):
        id=serializers.IntegerField(min_value=1,required=False)
    data,error=parse(request,ReadInput)
    if error is not None:return error
    qs=Notification.objects.filter(user=request.user,read_at__isnull=True)
    if "id" in data:qs=qs.filter(pk=data["id"])
    qs.update(read_at=timezone.now())
    return JsonResponse({"ok":True})
