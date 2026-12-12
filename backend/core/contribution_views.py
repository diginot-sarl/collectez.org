"""Public confirmed contributions and consent-based, moderated support messages."""
from django.db import transaction
from django.db.models import Case, When, Value, DecimalField, F
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from rest_framework import serializers
from .account_views import auth_required, parse, rate_limit
from .campaign_permissions import can_edit, lock_campaign
from .campaign_audit import record
from .organization_views import verified, not_found
from .personal_views import page_result
from .models import Campaign, Payment, Message

class Preferences(serializers.Serializer):
    public_name=serializers.CharField(max_length=120,allow_blank=True)
    hide_amount=serializers.BooleanField()

class SupportMessage(serializers.Serializer):
    text=serializers.CharField(max_length=2000,allow_blank=True)

class Moderation(serializers.Serializer):
    approved=serializers.BooleanField()

def confirmed(campaign):
    return Payment.objects.filter(contributor__campaign=campaign,status=Payment.Status.CONFIRMED,currency=campaign.currency)

def public_row(p):
    return {"name":p.public_name or "Anonyme","amount":None if p.hide_amount else str(p.amount),
        "currency":p.currency,"date":(p.confirmed_at or p.created_at).date().isoformat()}

@never_cache
@require_GET
def public_contributions(request,slug):
    c=get_object_or_404(Campaign,slug=slug,status=Campaign.Status.PUBLISHED)
    qs=confirmed(c)
    sort=request.GET.get("sort","recent")
    if sort=="oldest":
        qs=qs.order_by(F("confirmed_at").asc(nulls_last=True),"created_at","pk")
    elif sort=="amount":
        # Hidden amounts never participate in ordering, including tie-breaks.
        qs=qs.annotate(visible_amount=Case(When(hide_amount=False,then=F("amount")),default=Value(None),output_field=DecimalField(max_digits=14,decimal_places=2))).order_by(F("visible_amount").desc(nulls_last=True),"-created_at","-pk")
    else:
        qs=qs.order_by(F("confirmed_at").desc(nulls_last=True),"-created_at","-pk")
    return page_result(request,qs,public_row)

@never_cache
@require_GET
def public_messages(request,slug):
    c=get_object_or_404(Campaign,slug=slug,status=Campaign.Status.PUBLISHED)
    qs=Message.objects.filter(campaign=c,approved=True,payment__in=confirmed(c)).select_related("payment").order_by("-created_at","-pk")
    return page_result(request,qs,lambda m:{"name":m.payment.public_name or "Anonyme","text":m.text,"date":m.created_at.date().isoformat()})

def private_row(p):
    m=Message.objects.filter(payment=p,campaign=p.contributor.campaign).first()
    return {"reference":str(p.reference),"contribution_code":p.contribution_code,"campaign_title":p.contributor.campaign.title,"campaign_slug":p.contributor.campaign.slug,
        "campaign_public":p.contributor.campaign.status==Campaign.Status.PUBLISHED,
        "amount":str(p.amount),"currency":p.currency,"status":p.status,"confirmed_at":p.confirmed_at.isoformat() if p.confirmed_at else None,
        "created_at":p.created_at.isoformat(),"public_name":p.public_name,"hide_amount":p.hide_amount,
        "message":m.text if m else "","message_approved":m.approved if m else False}

def owned(request,reference):
    return Payment.objects.select_related("contributor__campaign").filter(reference=reference,contributor__user=request.user).first()

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def contribution(request,reference):
    denied=auth_required(request)
    if denied is not None:
        return denied
    p=owned(request,reference)
    if not p:
        return not_found()
    if request.method=="GET":
        return JsonResponse(private_row(p))
    denied=verified(request)
    if denied is not None:
        return denied
    data,error=parse(request,Preferences)
    if error is not None:
        return error
    with transaction.atomic():
        c=lock_campaign(p.contributor.campaign_id)
        p=Payment.objects.select_for_update().filter(pk=p.pk,contributor__user=request.user,status=Payment.Status.CONFIRMED,currency=c.currency).first()
        if not p:
            return JsonResponse({"detail":"Contribution confirmée requise."},status=409)
        p.public_name=data["public_name"]
        p.hide_amount=data["hide_amount"]
        p.save(update_fields=["public_name","hide_amount"])
        return JsonResponse(private_row(p))

@never_cache
@csrf_protect
@require_POST
def message(request,reference):
    denied=auth_required(request)
    if denied is not None:
        return denied
    denied=verified(request)
    if denied is not None:
        return denied
    blocked=rate_limit(request,"support-message",20)
    if blocked is not None:
        return blocked
    p=owned(request,reference)
    if not p:
        return not_found()
    data,error=parse(request,SupportMessage,max_bytes=16*1024)
    if error is not None:
        return error
    with transaction.atomic():
        c=lock_campaign(p.contributor.campaign_id)
        p=Payment.objects.select_for_update().filter(pk=p.pk,contributor__user=request.user,status=Payment.Status.CONFIRMED,currency=c.currency).first()
        if not p or c.status!=Campaign.Status.PUBLISHED:
            return JsonResponse({"detail":"Une contribution confirmée à une cagnotte publiée est requise."},status=409)
        if not data["text"]:
            Message.objects.filter(payment=p,campaign=c).delete()
        else:
            Message.objects.update_or_create(payment=p,defaults={"campaign":c,"author":request.user,"text":data["text"],"approved":False})
        return JsonResponse(private_row(p))

@never_cache
@require_GET
def manage_messages(request,pk):
    denied=auth_required(request)
    if denied is not None:
        return denied
    c=get_object_or_404(Campaign,pk=pk)
    if not can_edit(c,request.user):
        return not_found()
    qs=Message.objects.filter(campaign=c,payment__in=confirmed(c)).select_related("payment").order_by("approved","-created_at","-pk")
    return page_result(request,qs,lambda m:{"id":m.pk,"name":m.payment.public_name or "Anonyme","text":m.text,"approved":m.approved,"created_at":m.created_at.isoformat()})

@never_cache
@csrf_protect
@require_POST
def moderate(request,pk,message_id):
    denied=auth_required(request)
    if denied is not None:
        return denied
    denied=verified(request)
    if denied is not None:
        return denied
    data,error=parse(request,Moderation)
    if error is not None:
        return error
    with transaction.atomic():
        c=lock_campaign(pk)
        if not can_edit(c,request.user):
            return not_found()
        m=Message.objects.select_for_update().filter(pk=message_id,campaign=c,payment__in=confirmed(c)).first()
        if not m:
            return not_found()
        if m.approved!=data["approved"]:
            m.approved=data["approved"]
            m.save(update_fields=["approved"])
            record(c,request.user,"message_approved" if m.approved else "message_hidden",["messages"])
        return JsonResponse({"approved":m.approved})
