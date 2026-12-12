import csv
import io
from unittest.mock import patch
from django.contrib.auth.models import Permission
from django.test import TestCase
from . import test_backoffice
from .models import Campaign, CampaignType, Contributor, Payment, PaymentIntent, PlatformAudit
import uuid

class FinancialBackofficeTests(TestCase):
    setUp=test_backoffice.BackofficeTests.setUp
    login=test_backoffice.BackofficeTests.login
    grant=test_backoffice.BackofficeTests.grant
    def test_campaign_moderation_public_and_restore(self):
        self.login(self.admin)
        path=self.base+f"campaigns/{self.c.pk}/status/"
        r=self.client.post(path,{"suspended":True,"reason":"Contrôle nécessaire"},content_type="application/json",HTTP_X_CSRFTOKEN=self.token)
        self.assertEqual(r.status_code,200,r.content)
        self.assertEqual(self.client.get("/api/v1/campaigns/cause/").status_code,404)
        self.assertEqual(self.client.get("/api/v1/checkout/cause/").status_code,404)
        self.assertEqual(self.client.get(self.base+"campaigns/?status=suspended").json()["count"],1)
        self.assertEqual(self.client.post(path,{"suspended":False,"reason":"Contrôle terminé"},content_type="application/json",HTTP_X_CSRFTOKEN=self.token).status_code,200)
        self.assertEqual(self.client.get("/api/v1/campaigns/cause/").status_code,200)
        self.assertEqual(PlatformAudit.objects.filter(target_type="campaign").count(),2)

    def test_campaign_readonly_cannot_suspend(self):
        self.grant("view_campaign")
        self.login(self.staff)
        self.assertEqual(self.client.get(self.base+"campaigns/").status_code,200)
        self.assertEqual(self.client.post(self.base+f"campaigns/{self.c.pk}/status/",{"suspended":True,"reason":"Contrôle"},content_type="application/json",HTTP_X_CSRFTOKEN=self.token).status_code,403)

    def test_category_creation_edit_and_duplicate(self):
        self.login(self.admin)
        data={"name":"Éducation","slug":"education","active":True}
        path=self.base+"categories/"
        r=self.client.post(path,data,content_type="application/json",HTTP_X_CSRFTOKEN=self.token)
        self.assertEqual(r.status_code,201,r.content)
        self.assertEqual(self.client.post(path,data,content_type="application/json",HTTP_X_CSRFTOKEN=self.token).status_code,409)
        self.assertEqual(self.client.post(path+str(r.json()["id"])+"/",{"name":"Éducation","active":False},content_type="application/json",HTTP_X_CSRFTOKEN=self.token).status_code,200)
        self.assertFalse(any(c["slug"]=="education" for c in self.client.get("/api/v1/categories/").json()))

    def test_payment_code_search_isolation_and_export(self):
        self.c.title="=2+2"
        self.c.save(update_fields=["title"])
        p=Payment.objects.create(contributor=Contributor.objects.create(campaign=self.c),amount=25,currency="USD",status="confirmed")
        PaymentIntent.objects.create(campaign=self.c,idempotency_key=uuid.uuid4(),scope="guest:test",amount=100,currency="USD",state="succeeded")
        self.login(self.admin)
        self.assertEqual(self.client.get(self.base+"payments/?code="+p.contribution_code).json()["count"],1)
        self.assertEqual(self.client.get(self.base+"payments/?code="+p.contribution_code[:5]).json()["count"],0)
        self.assertEqual(self.client.get(self.base+"payments/"+p.contribution_code+"/").json()["code"],p.contribution_code)
        self.assertEqual(self.client.get(self.base+"sandbox/").json()["count"],1)
        r=self.client.post(self.base+"payments/export/?currency=USD",{},HTTP_X_CSRFTOKEN=self.token)
        self.assertEqual(r.status_code,200,r.content)
        rows=list(csv.reader(io.StringIO(r.content.decode("utf-8-sig")),delimiter=";"))
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[1][0],p.contribution_code)
        self.assertEqual(rows[1][1],"'=2+2")
        self.assertEqual(PlatformAudit.objects.filter(action="payments_exported").count(),1)
        self.grant("view_payment")
        self.login(self.staff)
        self.assertEqual(self.client.get(self.base+"payments/").status_code,200)
        self.assertEqual(self.client.post(self.base+"payments/export/",{},HTTP_X_CSRFTOKEN=self.token).status_code,403)
        self.assertEqual(self.client.get(self.base+"sandbox/").status_code,403)

    def test_sandbox_reconciliation_permission(self):
        i=PaymentIntent.objects.create(campaign=self.c,idempotency_key=uuid.uuid4(),scope="guest:test",amount=100,currency="USD",state="ready",provider_intent_id="intent-test")
        self.grant("view_paymentintent")
        self.login(self.staff)
        url=self.base+"sandbox/"+str(i.reference)+"/reconcile/"
        self.assertEqual(self.client.post(url,{},HTTP_X_CSRFTOKEN=self.token).status_code,403)
        self.grant("change_paymentintent")
        with patch("core.backoffice_finance.reconcile",return_value=i) as call:
            self.assertEqual(self.client.post(url,{},HTTP_X_CSRFTOKEN=self.token).status_code,200)
            call.assert_called_once_with(i.pk)
        self.assertEqual(PlatformAudit.objects.filter(action="sandbox_reconcile_requested").count(),1)
