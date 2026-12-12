"""Session-scoped UAT checkout API. No browser callback can confirm a payment."""
import uuid
from decimal import Decimal
from django.http import JsonResponse
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods,require_GET,require_POST
from rest_framework import serializers
from .account_views import parse,rate_limit
from .models import Campaign,PaymentIntent
from .campaign_permissions import lock_campaign
from .payment_reconciliation import reconcile,ReconcileError
from .payment_intents import checkout_config,donor_scope,reserve,create_remote,IntentConflict,CheckoutDisabled,OPEN

class ContributionInput(serializers.Serializer):
    amount=serializers.DecimalField(max_digits=14,decimal_places=2,min_value=Decimal("1.00"))

def disabled():
    return JsonResponse({"detail":"Checkout de test indisponible."},status=503)

def describe(intent):
    data={"reference":str(intent.reference),"amount":str(intent.amount),"currency":intent.currency,
        "state":intent.state,"environment":"uat","can_reconcile":bool(intent.provider_intent_id and intent.state in OPEN),"can_cancel":bool(intent.provider_intent_id and intent.state in OPEN and not intent.cancellation_requested_at)}
    return data

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def checkout(request,slug):
    campaign=get_object_or_404(Campaign,slug=slug,status=Campaign.Status.PUBLISHED)
    try:
        checkout_config(campaign)
    except CheckoutDisabled:
        return disabled()
    if request.method=="GET":
        if not request.user.is_authenticated and not donor_scope(request):
            request.session.create()
        scope=donor_scope(request)
        active=PaymentIntent.objects.filter(campaign=campaign,scope=scope or "",state__in=OPEN).first()
        return JsonResponse({"environment":"uat","currency":campaign.currency,"minimum_amount":"1.00",
            "active_intent":describe(active) if active else None})
    scope=donor_scope(request)
    if not scope:
        return JsonResponse({"detail":"Initialisez d'abord votre session de contribution."},status=409)
    raw_key=request.headers.get("Idempotency-Key","")
    try:
        key=uuid.UUID(raw_key)
        if key.version!=4 or str(key)!=raw_key:
            raise ValueError
    except (ValueError,AttributeError):
        return JsonResponse({"detail":"Clé d'idempotence UUID v4 requise."},status=400)
    data,error=parse(request,ContributionInput)
    if error is not None:
        return error
    blocked=rate_limit(request,"uat-checkout",30)
    if blocked is not None:
        return blocked
    try:
        intent,fresh,config=reserve(campaign,scope,request.user if request.user.is_authenticated else None,key,data["amount"])
    except IntentConflict:
        return JsonResponse({"detail":"Une tentative existe déjà ou la clé ne correspond pas à cette demande. Ne relancez pas le paiement."},status=409)
    except CheckoutDisabled:
        return disabled()
    if fresh:
        intent=create_remote(intent,config)
    status=201 if fresh and intent.state==PaymentIntent.State.READY else 200
    if intent.state in (PaymentIntent.State.CREATING,PaymentIntent.State.UNCERTAIN):
        status=202
    elif intent.state==PaymentIntent.State.REJECTED:
        status=502
    return JsonResponse(describe(intent),status=status)

@never_cache
@require_GET
def status(request,reference):
    scope=donor_scope(request)
    intent=PaymentIntent.objects.select_related("campaign").filter(reference=reference,scope=scope or "").first()
    if not intent:
        return JsonResponse({"detail":"Tentative introuvable."},status=404)
    return JsonResponse(describe(intent))

@never_cache
@csrf_protect
@require_POST
def launch(request,reference):
    scope=donor_scope(request)
    base=PaymentIntent.objects.filter(reference=reference,scope=scope or "").first()
    if not base:
        return JsonResponse({"detail":"Tentative introuvable."},status=404)
    with transaction.atomic():
        campaign=lock_campaign(base.campaign_id)
        row=PaymentIntent.objects.select_for_update().filter(reference=reference,scope=scope or "").first()
        if not row:
            return JsonResponse({"detail":"Tentative introuvable."},status=404)
        if row.state!=PaymentIntent.State.READY or not row.checkout_url:
            return JsonResponse({"detail":"Modale déjà ouverte ou indisponible. Vérifiez le statut."},status=409)
        try:
            checkout_config(campaign)
        except CheckoutDisabled:
            return disabled()
        url=row.checkout_url
        # Reserve the launch before returning the URL. A lost response or a
        # browser crash is ambiguous: never issue the URL a second time.
        row.state=PaymentIntent.State.UNCERTAIN
        row.checkout_url=""
        row.save(update_fields=["state","checkout_url","updated_at"])
        return JsonResponse({**describe(row),"checkout_url":url})

@never_cache
@csrf_protect
@require_POST
def reconcile_intent(request,reference,action):
    scope=donor_scope(request)
    row=PaymentIntent.objects.filter(reference=reference,scope=scope or "").first()
    if not row:
        return JsonResponse({"detail":"Tentative introuvable."},status=404)
    blocked=rate_limit(request,"uat-reconcile",30)
    if blocked is not None:
        return blocked
    try:
        row=reconcile(row.pk,action)
    except ReconcileError as exc:
        return JsonResponse({"detail":str(exc)},status=409)
    return JsonResponse(describe(row))
