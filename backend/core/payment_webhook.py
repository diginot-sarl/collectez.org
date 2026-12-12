"""Signed UAT events. Never create real Payment or Contributor rows."""
import hashlib
import hmac
import json
import os
import uuid
from django.core.exceptions import RequestDataTooBig
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from .epaylink import verify_signature, safe_id, amount_string, EpaylinkError
from .models import PaymentIntent, PaymentWebhookEvent

def error(status):
    return JsonResponse({"detail":"Webhook non accepté."},status=status)

def normalize_id(value):
    if isinstance(value,int) and not isinstance(value,bool) and value>0:
        value=str(value)
    return safe_id(value)

@csrf_exempt
@never_cache
@require_POST
def epaylink_webhook(request):
    # Continue handling existing UAT intents when new checkout is disabled.
    key=os.getenv("EPAYLINK_KEY_ID","")
    secret=os.getenv("EPAYLINK_SECRET_KEY","")
    if os.getenv("EPAYLINK_ENV","uat")!="uat" or not key or not secret:
        return error(503)
    if not hmac.compare_digest(request.headers.get("X-API-Key","").encode(),key.encode()):
        return error(401)
    if request.content_type!="application/json":
        return error(415)
    try:
        if int(request.META.get("CONTENT_LENGTH") or "0")>65536:
            return error(413)
        raw=request.body
    except (RequestDataTooBig,ValueError):
        return error(413)
    if len(raw)>65536:
        return error(413)
    if not verify_signature(secret,request.headers.get("X-Timestamp"),request.headers.get("X-Signature"),raw):
        return error(401)
    try:
        data=json.loads(raw)
        if not isinstance(data,dict):
            raise ValueError
        reference=uuid.UUID(data["external_reference"])
        if str(reference)!=data["external_reference"]:
            raise ValueError
        remote=normalize_id(data["payment_intent_id"])
        amount=amount_string(data["amount"])
        currency=data["currency"]
        status=data["status"]
        if currency not in ("USD","CDF") or not isinstance(status,str) or not 1<=len(status)<=40:
            raise ValueError
        if status=="succeeded":
            txn=normalize_id(data["transaction_id"])
            payment=normalize_id(data["payment_id"])
    except (KeyError,TypeError,ValueError,AttributeError,EpaylinkError):
        return error(400)
    digest=hashlib.sha256(raw).hexdigest()
    try:
        with transaction.atomic():
            row=PaymentIntent.objects.select_for_update().filter(reference=reference,environment="uat").first()
            if not row:
                return error(404)
            if row.currency!=currency or amount_string(row.amount)!=amount:
                return error(409)
            if row.provider_intent_id and row.provider_intent_id!=remote:
                return error(409)
            if row.state==PaymentIntent.State.REJECTED:
                return error(409)
            if status=="succeeded":
                if row.state==PaymentIntent.State.SUCCEEDED:
                    if row.provider_transaction_id!=txn or row.provider_payment_id!=payment:
                        return error(409)
                else:
                    row.provider_intent_id=remote
                    row.provider_transaction_id=txn
                    row.provider_payment_id=payment
                    row.provider_status="succeeded"
                    row.state=PaymentIntent.State.SUCCEEDED
                    row.confirmed_at=timezone.now()
                    row.checkout_url=""
                    row.save(update_fields=["provider_intent_id","provider_transaction_id","provider_payment_id","state","provider_status","confirmed_at","checkout_url","updated_at"])
            elif not row.provider_intent_id:
                return error(409)
            # Non-success events are observations, not terminal transitions.
            PaymentWebhookEvent.objects.get_or_create(body_digest=digest,defaults={"intent":row,"provider_status":status})
    except IntegrityError:
        return error(409)
    return JsonResponse({"received":True,"confirmed":status=="succeeded"})
