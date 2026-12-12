from unittest.mock import patch
from django.test import TestCase,override_settings
from django.core.management import call_command
from . import test_backoffice
from .models import Contributor,Payment,SupportCase,Notification,PlatformAudit
from .notification_service import enqueue,confirmed_contribution

class SupportTests(TestCase):
    setUp=test_backoffice.BackofficeTests.setUp
    login=test_backoffice.BackofficeTests.login
    grant=test_backoffice.BackofficeTests.grant

    def request_case(self,kind="refund"):
        return self.client.post("/api/v1/account/support/",{"kind":kind,"code":self.payment.contribution_code,"description":"Demande de vérification du paiement."},content_type="application/json",HTTP_X_CSRFTOKEN=self.token)

    def make_payment(self):
        self.payment=Payment.objects.create(contributor=Contributor.objects.create(campaign=self.c,user=self.user),amount=100,currency=self.c.currency,status="confirmed")
        return self.payment

    def test_private_case_and_duplicate(self):
        self.make_payment()
        self.login(self.user)
        self.assertEqual(self.request_case().status_code,201)
        self.assertEqual(self.request_case().status_code,409)
        self.assertEqual(self.client.get("/api/v1/account/support/").json()["count"],1)
        self.login(self.staff)
        self.assertEqual(self.client.get("/api/v1/account/support/").json()["count"],0)
        self.assertEqual(self.request_case().status_code,403)

    def test_code_not_authentication(self):
        self.make_payment()
        self.admin.email_verified_at=self.user.email_verified_at
        self.admin.save(update_fields=["email_verified_at"])
        self.login(self.admin)
        self.assertEqual(self.request_case().status_code,404)

    def test_report_requires_published_campaign(self):
        self.login(self.user)
        data={"kind":"report","campaign_slug":self.c.slug,"description":"Vérifier cette cagnotte."}
        self.assertEqual(self.client.post("/api/v1/account/support/",data,content_type="application/json",HTTP_X_CSRFTOKEN=self.token).status_code,201)
        self.c.status="suspended";self.c.save(update_fields=["status"])
        self.assertEqual(self.client.post("/api/v1/account/support/",data,content_type="application/json",HTTP_X_CSRFTOKEN=self.token).status_code,404)

    def test_closing_case_never_refunds_payment(self):
        self.make_payment()
        self.login(self.user)
        r=self.request_case()
        self.assertEqual(r.status_code,201,r.content)
        ref=r.json()["reference"]
        self.login(self.admin)
        self.assertEqual(self.client.get(self.base+"support/?code="+self.payment.contribution_code).json()["count"],1)
        r=self.client.post(self.base+"support/"+ref+"/",{"state":"closed","resolution":"Examen administratif terminé."},content_type="application/json",HTTP_X_CSRFTOKEN=self.token)
        self.assertEqual(r.status_code,200,r.content)
        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status,"confirmed")
        self.assertEqual(PlatformAudit.objects.filter(action="support_closed").count(),1)
        self.assertEqual(SupportCase.objects.get().state,"closed")

    def test_staff_permission(self):
        self.make_payment()
        self.login(self.user)
        ref=self.request_case().json()["reference"]
        self.grant("view_supportcase")
        self.login(self.staff)
        self.assertEqual(self.client.get(self.base+"support/").status_code,200)
        self.assertEqual(self.client.post(self.base+"support/"+ref+"/",{"state":"closed","resolution":"Contrôle terminé."},content_type="application/json",HTTP_X_CSRFTOKEN=self.token).status_code,403)

    def test_notifications_scoped_and_deduplicated(self):
        enqueue(self.user.pk,"test","Message")
        enqueue(self.user.pk,"test","Message")
        enqueue(self.staff.pk,"test","Autre")
        self.login(self.user)
        r=self.client.get("/api/v1/account/notifications/").json()
        self.assertEqual(r["count"],1)
        self.assertEqual(r["unread"],1)
        self.assertEqual(self.client.post("/api/v1/account/notifications/read/",{},HTTP_X_CSRFTOKEN=self.token,content_type="application/json").status_code,200)
        self.assertEqual(self.client.get("/api/v1/account/notifications/").json()["unread"],0)
        self.assertIsNone(Notification.objects.get(user=self.staff).read_at)

    def test_confirmation_code_and_deduplication(self):
        p=self.make_payment()
        confirmed_contribution(p)
        confirmed_contribution(p)
        n=Notification.objects.get(user=self.user,event_key=f"payment:{p.pk}:confirmed")
        self.assertIn(p.contribution_code,n.text)

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend")
    def test_outbox_no_duplicate_send(self):
        enqueue(self.user.pk,"event","Notification")
        with patch("core.management.commands.send_notifications.send_mail",return_value=1) as send:
            call_command("send_notifications")
            call_command("send_notifications")
            self.assertEqual(send.call_count,1)
        self.assertEqual(Notification.objects.get(user=self.user,event_key="event").email_state,"sent")
