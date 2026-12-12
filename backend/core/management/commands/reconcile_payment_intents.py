"""Bounded opt-in UAT reconciliation; safe for a scheduler, no payment creation."""
from datetime import timedelta
from django.core.management.base import BaseCommand,CommandError
from django.db.models import Q, F
from django.utils import timezone
from core.models import PaymentIntent
from core.payment_intents import OPEN
from core.payment_reconciliation import reconcile,ReconcileError

class Command(BaseCommand):
    help="Reconcile existing UAT intents. No production or automatic cancellation."
    def add_arguments(self,parser):
        parser.add_argument("--reference")
        parser.add_argument("--provider-id")
        parser.add_argument("--limit",type=int,default=20)

    def handle(self,*args,**options):
        reference=options["reference"]
        remote=options["provider_id"]
        if remote and not reference:
            raise CommandError("--provider-id requires --reference")
        if not 1<=options["limit"]<=100:
            raise CommandError("--limit must be between 1 and 100")
        qs=PaymentIntent.objects.filter(environment="uat",state__in=OPEN)
        if reference:
            try:
                rows=list(qs.filter(reference=reference))
            except Exception:
                raise CommandError("Invalid reference") from None
            if not rows:
                raise CommandError("Open UAT intent not found")
        else:
            rows=list(qs.filter(provider_intent_id__isnull=False).filter(
                Q(last_checked_at__isnull=True)|Q(last_checked_at__lte=timezone.now()-timedelta(seconds=30))
            ).order_by(F("last_checked_at").asc(nulls_first=True),"pk")[:options["limit"]])
        failed=0
        for row in rows:
            try:
                result=reconcile(row.pk,remote_id=remote)
                self.stdout.write(f"{row.reference}: {result.state}")
            except ReconcileError:
                failed+=1
                self.stderr.write(f"{row.reference}: verification required")
        self.stdout.write(f"Checked: {len(rows)}; unverified: {failed}")
        if failed:
            raise CommandError("Some intents require verification")
