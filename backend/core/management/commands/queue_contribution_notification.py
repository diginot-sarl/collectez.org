from django.core.management.base import BaseCommand,CommandError
from django.db import transaction
from core.models import Payment
from core.notification_service import confirmed_contribution
class Command(BaseCommand):
    help="Queue confirmation for an existing verified real Payment (never UAT)."
    def add_arguments(self,parser):parser.add_argument("code")
    def handle(self,*args,**options):
        with transaction.atomic():
            p=Payment.objects.select_for_update().filter(contribution_code=options["code"],status="confirmed").first()
            if not p or p.currency!=p.contributor.campaign.currency:raise CommandError("Confirmed contribution not found")
            confirmed_contribution(p)
        self.stdout.write("Notification events queued (deduplicated).")
