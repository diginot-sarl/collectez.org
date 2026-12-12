"""Drain pending transactional notifications using configured Django SMTP (Resend)."""
from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand,CommandError
from django.db import transaction
from django.utils import timezone
from core.models import Notification

class Command(BaseCommand):
    help="Deliver queued notifications. Ambiguous sends are never retried automatically."
    def add_arguments(self,parser):
        parser.add_argument("--limit",type=int,default=50)
    def handle(self,*args,**options):
        if not 1<=options["limit"]<=200:raise CommandError("Limit must be between 1 and 200")
        # Never mark console or dummy sends as real SMTP acceptance.
        if settings.EMAIL_BACKEND!="django.core.mail.backends.smtp.EmailBackend":
            raise CommandError("SMTP must be configured before delivering notifications")
        ids=list(Notification.objects.filter(email_state="pending",user__is_active=True,user__email_verified_at__isnull=False).order_by("pk").values_list("pk",flat=True)[:options["limit"]])
        sent=0
        for pk in ids:
            with transaction.atomic():
                n=Notification.objects.select_for_update().get(pk=pk)
                if n.email_state!="pending":continue
                user=n.user
                if not user.is_active or not user.email_verified_at:continue
                n.email_state="sending"
                n.email_updated_at=timezone.now()
                n.save(update_fields=["email_state","email_updated_at"])
            try:
                result=send_mail("Notification — Collectez.org",n.text+"\n\nConnectez-vous à votre espace personnel : "+settings.PUBLIC_SITE_URL+"/my-account",settings.DEFAULT_FROM_EMAIL,[user.email],fail_silently=False)
            except Exception:
                result=0
            Notification.objects.filter(pk=pk,email_state="sending").update(email_state="sent" if result==1 else "uncertain",email_updated_at=timezone.now())
            sent+=int(result==1)
        self.stdout.write(f"Accepted by SMTP: {sent}; selected: {len(ids)}")
