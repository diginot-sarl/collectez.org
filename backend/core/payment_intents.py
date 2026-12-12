"""Reserve a UAT intent before network I/O. Unknown outcomes are never automatically retried."""
import hashlib
import os
from django.utils import timezone
from django.db import IntegrityError, transaction
from django.core.exceptions import ValidationError
from .models import Campaign, PaymentIntent, phone_validator
from .campaign_permissions import lock_campaign
from .epaylink import EpaylinkClient,EpaylinkConfig,EpaylinkError,EpaylinkRejected,safe_id,validate_checkout,amount_string

OPEN=(PaymentIntent.State.CREATING,PaymentIntent.State.READY,PaymentIntent.State.UNCERTAIN)

class IntentConflict(Exception):
    pass

class CheckoutDisabled(Exception):
    pass

def checkout_config(campaign):
    allowed={s.strip() for s in os.getenv("EPAYLINK_UAT_CAMPAIGN_SLUGS","").split(",") if s.strip()}
    if campaign.status!=Campaign.Status.PUBLISHED or campaign.slug not in allowed:
        raise CheckoutDisabled
    try:
        phone_validator(campaign.reception_phone)
        return EpaylinkConfig.from_env()
    except (ValidationError,EpaylinkError):
        raise CheckoutDisabled from None

def donor_scope(request):
    if request.user.is_authenticated:
        return "user:"+str(request.user.pk)
    key=request.session.session_key
    # A prior bootstrap GET must have set a persistent cookie.
    if not key or not request.session.exists(key):
        return None
    return "guest:"+hashlib.sha256(key.encode()).hexdigest()

def reserve(campaign,scope,user,key,amount):
    try:
        with transaction.atomic():
            current=lock_campaign(campaign.pk)
            config=checkout_config(current)
            existing=PaymentIntent.objects.filter(idempotency_key=key).first()
            if existing:
                if existing.scope!=scope or existing.campaign_id!=current.pk or existing.amount!=amount or existing.currency!=current.currency:
                    raise IntentConflict
                return existing,False,config
            if PaymentIntent.objects.filter(scope=scope,campaign=current,state__in=OPEN).exists():
                raise IntentConflict
            intent=PaymentIntent.objects.create(idempotency_key=key,scope=scope,user=user,campaign=current,
                amount=amount,currency=current.currency,intended_reception_phone=current.reception_phone)
            return intent,True,config
    except IntegrityError:
        # Global key collision or competing reservation: no remote call.
        raise IntentConflict from None

def create_remote(intent,config):
    # Called only by the process which committed the initial reservation.
    # Crash after reservation or remote success leaves CREATING: reconcile, never resend.
    try:
        data=EpaylinkClient(config).create_intent(str(intent.reference),intent.amount,intent.currency)
        remote_id=safe_id(data.get("id"))
        checkout=validate_checkout(data.get("checkout_url"))
        if len(checkout)>8192 or data.get("external_reference")!=str(intent.reference) or data.get("currency")!=intent.currency or amount_string(data.get("amount"))!=amount_string(intent.amount) or data.get("status")!="pending":
            raise EpaylinkError("Mismatched intent")
    except EpaylinkRejected as exc:
        # Documented authentication rejection only; other responses are uncertain.
        state=PaymentIntent.State.REJECTED if exc.status in (401,403) else PaymentIntent.State.UNCERTAIN
        PaymentIntent.objects.filter(pk=intent.pk,state=PaymentIntent.State.CREATING).update(state=state,updated_at=timezone.now())
    except EpaylinkError:
        PaymentIntent.objects.filter(pk=intent.pk,state=PaymentIntent.State.CREATING).update(state=PaymentIntent.State.UNCERTAIN,updated_at=timezone.now())
    else:
        try:
            with transaction.atomic():
                row=PaymentIntent.objects.select_for_update().get(pk=intent.pk)
                if row.state==PaymentIntent.State.CREATING:
                    row.provider_intent_id=remote_id
                    row.checkout_url=checkout
                    row.state=PaymentIntent.State.READY
                    row.save(update_fields=["provider_intent_id","checkout_url","state","updated_at"])
        except IntegrityError:
            PaymentIntent.objects.filter(pk=intent.pk,state=PaymentIntent.State.CREATING).update(state=PaymentIntent.State.UNCERTAIN,updated_at=timezone.now())
    intent.refresh_from_db()
    return intent
