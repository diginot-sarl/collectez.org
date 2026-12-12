"""Administrative registers; financial records remain read-only."""
import csv
import re
from django.db import transaction,IntegrityError
from django.db.models import Q, Count, Sum, F
from django.http import JsonResponse,HttpResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET,require_POST,require_http_methods
from rest_framework import serializers
from .models import Campaign,CampaignType,Payment,PaymentIntent,PlatformAudit
from .backoffice_views import denied
from .account_views import parse,rate_limit
from .personal_views import page_result
from .campaign_permissions import lock_campaign
from .payment_reconciliation import reconcile,ReconcileError
from .payment_intents import OPEN
from .notification_service import campaign_event

def fail(message,status=400):
    return JsonResponse({"detail":message},status=status)

def log(request,action,target,pk,reason):
    PlatformAudit.objects.create(actor=request.user,action=action,target_type=target,target_id=str(pk),reason=reason)

def write_permission(request,section,permission):
    error=denied(request,section)
    if error is not None:
        return error
    if not request.user.has_perm(permission):
        return fail("Action non autorisée.",403)
    return rate_limit(request,"backoffice-"+section,60)

def campaign_row(c,actor):
    return {"id":c.pk,"title":c.title,"slug":c.slug,"organization":c.organization.name if c.organization_id else None,
        "category":c.campaign_type.name,"goal":str(c.goal),"currency":c.currency,"status":c.status,
        "created_at":c.created_at.isoformat(),"can_moderate":actor.has_perm("core.change_campaign") and c.status in ("published","suspended")}

@never_cache
@require_GET
def campaigns(request):
    error=denied(request,"campaigns")
    if error is not None:return error
    qs=Campaign.objects.select_related("campaign_type","organization")
    q=request.GET.get("q","").strip()[:160]
    if q:qs=qs.filter(Q(title__icontains=q)|Q(slug__icontains=q)|Q(organization__name__icontains=q))
    status=request.GET.get("status","")
    if status in Campaign.Status.values:qs=qs.filter(status=status)
    else:qs=qs.exclude(status=Campaign.Status.DISCARDED)
    return page_result(request,qs.order_by("-created_at","-pk"),lambda c:campaign_row(c,request.user))

class CampaignStatus(serializers.Serializer):
    suspended=serializers.BooleanField()
    reason=serializers.CharField(min_length=5,max_length=500)

@never_cache
@csrf_protect
@require_POST
def campaign_status(request,pk):
    error=write_permission(request,"campaigns","core.change_campaign")
    if error is not None:return error
    data,error=parse(request,CampaignStatus)
    if error is not None:return error
    with transaction.atomic():
        c=lock_campaign(pk)
        desired=Campaign.Status.SUSPENDED if data["suspended"] else Campaign.Status.PUBLISHED
        if c.status not in (Campaign.Status.PUBLISHED,Campaign.Status.SUSPENDED):
            return fail("Seule une cagnotte publiée ou suspendue peut être modérée.",409)
        if c.status!=desired:
            c.status=desired
            c.save(update_fields=["status"])
            log(request,"campaign_suspended" if data["suspended"] else "campaign_restored","campaign",c.pk,data["reason"])
            event=PlatformAudit.objects.filter(target_type="campaign",target_id=str(c.pk)).first()
            campaign_event(c,f"platform:{event.pk}","Cagnotte suspendue" if data["suspended"] else "Cagnotte rétablie")
        return JsonResponse(campaign_row(c,request.user))

class CategoryInput(serializers.Serializer):
    name=serializers.CharField(max_length=100)
    slug=serializers.RegexField(r"^[a-z0-9]+(?:-[a-z0-9]+)*$",max_length=50)
    active=serializers.BooleanField()

class CategoryEdit(serializers.Serializer):
    name=serializers.CharField(max_length=100)
    active=serializers.BooleanField()

def category_row(c,actor):
    return {"id":c.pk,"name":c.name,"slug":c.slug,"active":c.active,
        "can_edit":actor.has_perm("core.change_campaigntype")}

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def categories(request):
    error=denied(request,"categories")
    if error is not None:return error
    if request.method=="GET":
        qs=CampaignType.objects.order_by("name","pk")
        q=request.GET.get("q","").strip()[:100]
        if q:qs=qs.filter(Q(name__icontains=q)|Q(slug__icontains=q))
        result=page_result(request,qs,lambda c:category_row(c,request.user))
        # Permission for the add action accompanies the register.
        import json
        data=json.loads(result.content)
        return JsonResponse({**data,"can_add":request.user.has_perm("core.add_campaigntype")})
    error=write_permission(request,"categories","core.add_campaigntype")
    if error is not None:return error
    data,error=parse(request,CategoryInput)
    if error is not None:return error
    try:
        with transaction.atomic():
            c=CampaignType.objects.create(**data)
            log(request,"category_created","category",c.pk,"Création de catégorie")
    except IntegrityError:
        return fail("Identifiant de catégorie déjà utilisé.",409)
    return JsonResponse(category_row(c,request.user),status=201)

@never_cache
@csrf_protect
@require_POST
def category(request,pk):
    error=write_permission(request,"categories","core.change_campaigntype")
    if error is not None:return error
    data,error=parse(request,CategoryEdit)
    if error is not None:return error
    with transaction.atomic():
        c=get_object_or_404(CampaignType.objects.select_for_update(),pk=pk)
        if c.name!=data["name"] or c.active!=data["active"]:
            c.name=data["name"]
            c.active=data["active"]
            c.save(update_fields=["name","active"])
            log(request,"category_updated","category",c.pk,"Modification de catégorie")
    return JsonResponse(category_row(c,request.user))

def payment_query(params):
    qs=Payment.objects.select_related("contributor__campaign")
    code=params.get("code","").strip()
    if code:qs=qs.filter(contribution_code=code) if re.fullmatch(r"[1-9][0-9]{9}",code) else qs.none()
    if params.get("status") in Payment.Status.values:qs=qs.filter(status=params["status"])
    if params.get("currency") in Campaign.Currency.values:qs=qs.filter(currency=params["currency"])
    return qs.order_by("-created_at","-pk")

def payment_row(p):
    c=p.contributor.campaign
    return {"code":p.contribution_code,"campaign":c.title,"campaign_id":c.pk,"amount":str(p.amount),
        "currency":p.currency,"status":p.status,"currency_matches":p.currency==c.currency,
        "created_at":p.created_at.isoformat(),"confirmed_at":p.confirmed_at.isoformat() if p.confirmed_at else None}

@never_cache
@require_GET
def payments(request):
    error=denied(request,"payments")
    if error is not None:return error
    return page_result(request,payment_query(request.GET),payment_row)

@never_cache
@require_GET
def payment_detail(request,code):
    error=denied(request,"payments")
    if error is not None:return error
    p=get_object_or_404(payment_query({"code":code}),contribution_code=code)
    return JsonResponse({**payment_row(p),"provider_reference":p.provider_reference,"reference":str(p.reference)})

def csv_text(value):
    value=str(value or "")
    # Prevent spreadsheet formula execution on opening the export.
    return "'"+value if value.lstrip().startswith(("=","+","-","@")) or value.startswith(("\t","\r","\n")) else value

@never_cache
@csrf_protect
@require_POST
def export_payments(request):
    error=denied(request,"payments")
    if error is not None:return error
    # Exports contain private financial records; superusers only until a
    # dedicated export permission is introduced.
    if not request.user.is_superuser:return fail("Export réservé aux administrateurs principaux.",403)
    blocked=rate_limit(request,"backoffice-export",10)
    if blocked is not None:return blocked
    rows=list(payment_query(request.GET)[:5001])
    if len(rows)>5000:return fail("Affinez les filtres : 5 000 lignes maximum.",409)
    response=HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"]='attachment; filename="collectez-contributions.csv"'
    response.write("\ufeff")
    writer=csv.writer(response,delimiter=";")
    writer.writerow(["Code","Cagnotte","Montant","Devise","Statut","Date"])
    for p in rows:writer.writerow([p.contribution_code,csv_text(p.contributor.campaign.title),str(p.amount),p.currency,p.status,p.created_at.isoformat()])
    log(request,"payments_exported","payment","register",f"Export de {len(rows)} ligne(s)")
    return response

def intent_row(i,actor):
    return {"reference":str(i.reference),"campaign":i.campaign.title,"amount":str(i.amount),"currency":i.currency,
        "state":i.state,"provider_status":i.provider_status,"provider_intent_id":i.provider_intent_id,
        "last_checked_at":i.last_checked_at.isoformat() if i.last_checked_at else None,
        "created_at":i.created_at.isoformat(),"can_reconcile":actor.has_perm("core.change_paymentintent") and i.state in OPEN and bool(i.provider_intent_id)}

@never_cache
@require_GET
def sandbox(request):
    error=denied(request,"sandbox")
    if error is not None:return error
    qs=PaymentIntent.objects.filter(environment="uat").select_related("campaign")
    state=request.GET.get("status","")
    if state in PaymentIntent.State.values:qs=qs.filter(state=state)
    return page_result(request,qs.order_by("-created_at","-pk"),lambda i:intent_row(i,request.user))

@never_cache
@csrf_protect
@require_POST
def reconcile_sandbox(request,reference):
    error=write_permission(request,"sandbox","core.change_paymentintent")
    if error is not None:return error
    i=get_object_or_404(PaymentIntent,reference=reference,environment="uat")
    log(request,"sandbox_reconcile_requested","paymentintent",i.reference,"Vérification prestataire UAT")
    try:
        i=reconcile(i.pk)
    except ReconcileError as exc:
        return fail(str(exc),409)
    return JsonResponse(intent_row(i,request.user))
