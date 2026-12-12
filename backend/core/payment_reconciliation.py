"""Conservative UAT reconciliation. Never infer terminal outcomes from local timeouts."""
import os
from datetime import timedelta
from django.db import IntegrityError, transaction
from django.utils import timezone
from .epaylink import EpaylinkClient,EpaylinkConfig,EpaylinkError,amount_string,safe_id
from .models import PaymentIntent as Intent,PaymentReconciliation
from .payment_intents import OPEN
from .payment_webhook import normalize_id

TERMINAL={"failed":Intent.State.FAILED,"cancelled":Intent.State.CANCELLED,"expired":Intent.State.EXPIRED}
class ReconcileError(Exception):
    pass

def client_for_existing():
    # Existing UAT intents can be reconciled with checkout creation disabled.
    env=dict(os.environ)
    env["EPAYLINK_UAT_ENABLED"]="1"
    return EpaylinkClient(EpaylinkConfig.from_env(env))

def record(row,action,outcome):
    PaymentReconciliation.objects.create(intent=row,action=action,outcome=outcome)

def claim(pk,action,remote_id=None):
    now=timezone.now()
    with transaction.atomic():
        row=Intent.objects.select_for_update().get(pk=pk)
        if row.state not in OPEN:
            return row,None
        if row.last_checked_at and row.last_checked_at>now-timedelta(seconds=30):
            raise ReconcileError("Une vérification récente est en cours ou vient d’être effectuée.")
        if remote_id and row.provider_intent_id and row.provider_intent_id!=remote_id:
            raise ReconcileError("Identifiant prestataire différent de la réservation.")
        remote=row.provider_intent_id or remote_id
        if remote_id and not row.provider_intent_id and row.created_at>now-timedelta(minutes=2):
            raise ReconcileError("Attendez la fin de la création avant une récupération manuelle.")
        if not remote:
            raise ReconcileError("Identifiant prestataire absent. Rapprochement manuel requis.")
        safe_id(remote)
        if action=="cancel":
            if not row.provider_intent_id or row.cancellation_requested_at:
                raise ReconcileError("Annulation déjà demandée ou identifiant absent. Vérifiez le statut.")
            row.cancellation_requested_at=now
            row.state=Intent.State.UNCERTAIN
            row.checkout_url=""
        row.last_checked_at=now
        row.save(update_fields=["last_checked_at","cancellation_requested_at","state","checkout_url","updated_at"])
        record(row,action,"requested")
        return row,remote

def apply_snapshot(pk,remote,data,action):
    """GET intent response shape is a candidate contract; require all matching fields."""
    try:
        if not isinstance(data,dict) or normalize_id(data.get("id"))!=remote:
            raise ValueError
        reference=data["external_reference"]
        amount=amount_string(data["amount"])
        currency=data["currency"]
        status=data["status"]
        if not isinstance(status,str) or not 1<=len(status)<=40:
            raise ValueError
        if status=="succeeded":
            txn=normalize_id(data.get("transaction_id"))
            payment=normalize_id(data.get("payment_id"))
    except (KeyError,TypeError,ValueError,EpaylinkError):
        raise ReconcileError("Réponse prestataire incomplète ou non conforme.") from None
    with transaction.atomic():
        row=Intent.objects.select_for_update().get(pk=pk)
        if str(row.reference)!=reference or row.currency!=currency or amount_string(row.amount)!=amount or (row.provider_intent_id and row.provider_intent_id!=remote):
            raise ReconcileError("Réponse prestataire incompatible avec la réservation.")
        if row.state==Intent.State.SUCCEEDED:
            if status=="succeeded" and (row.provider_transaction_id!=txn or row.provider_payment_id!=payment):
                raise ReconcileError("Identifiants de confirmation contradictoires.")
            record(row,action,"already_confirmed")
            return row
        if row.state not in OPEN:
            record(row,action,"already_terminal")
            return row
        row.provider_intent_id=remote
        row.provider_status=status
        if status=="succeeded":
            row.provider_transaction_id=txn
            row.provider_payment_id=payment
            row.confirmed_at=timezone.now()
            row.state=Intent.State.SUCCEEDED
            row.checkout_url=""
        elif status in TERMINAL and os.getenv("EPAYLINK_UAT_TERMINAL_STATES_VERIFIED")=="1":
            # Only enable once the exact GET status semantics are validated in UAT.
            row.state=TERMINAL[status]
            row.checkout_url=""
        elif row.state==Intent.State.CREATING or (row.state==Intent.State.READY and status!="pending"):
            # No recovery of a signed checkout URL from an uncertain create.
            row.state=Intent.State.UNCERTAIN
            row.checkout_url=""
        row.save(update_fields=["provider_intent_id","provider_status","provider_transaction_id","provider_payment_id","confirmed_at","state","checkout_url","updated_at"])
        record(row,action,"confirmed" if row.state==Intent.State.SUCCEEDED else "terminal" if row.state not in OPEN else "observed")
        return row

def reconcile(pk,action="check",remote_id=None):
    try:
        client=client_for_existing()
        row,remote=claim(pk,action,remote_id)
    except EpaylinkError:
        raise ReconcileError("Configuration UAT indisponible.") from None
    if not remote:
        return row
    try:
        snapshot=client.get_intent(remote)
        row=apply_snapshot(pk,remote,snapshot,action)
        if action=="cancel" and row.state in OPEN and snapshot.get("status")=="pending":
            # Marked before network I/O. Never automatically retry cancellation.
            client.cancel_intent(remote)
            row=apply_snapshot(pk,remote,client.get_intent(remote),action)
        return row
    except (EpaylinkError,ReconcileError,IntegrityError):
        with transaction.atomic():
            row=Intent.objects.select_for_update().get(pk=pk)
            record(row,action,"unverified")
        raise ReconcileError("Résultat prestataire non vérifié. Conservez la tentative et contactez le support si nécessaire.") from None
