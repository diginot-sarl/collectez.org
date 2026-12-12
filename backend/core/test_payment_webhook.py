import json
import time
import uuid
from unittest.mock import patch
from django.test import Client, TestCase
from django.utils import timezone
from .epaylink import sign
from .models import User, Campaign, CampaignType, PaymentIntent, PaymentWebhookEvent, Payment, Contributor

class WebhookTests(TestCase):
    def setUp(self):
        owner=User.objects.create_user("owner@example.org","Strong-pass-2026!")
        category=CampaignType.objects.create(name="Santé",slug="health")
        self.campaign=Campaign.objects.create(owner=owner,campaign_type=category,title="Test",slug="uat",description="Test",goal=100,currency="USD",status="published",published_at=timezone.now(),reception_phone="+243810000000")
        self.intent=PaymentIntent.objects.create(idempotency_key=uuid.uuid4(),scope="guest:test",campaign=self.campaign,amount=5,currency="USD",intended_reception_phone=self.campaign.reception_phone,state="ready",provider_intent_id="intent-1",checkout_url="https://checkout-uat.epaie.link/?q=test&sig=test")
        self.payload={"external_reference":str(self.intent.reference),"payment_intent_id":"intent-1","transaction_id":"transaction-1","payment_id":"payment-1","amount":"5.00","currency":"USD","status":"succeeded"}
        self.env=patch.dict("os.environ",{"EPAYLINK_ENV":"uat","EPAYLINK_UAT_ENABLED":"0","EPAYLINK_KEY_ID":"test-key","EPAYLINK_SECRET_KEY":"test-secret"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.client=Client(enforce_csrf_checks=True)
        self.path="/api/v1/webhooks/epaylink/"

    def send(self,payload=None,secret="test-secret",key="test-key",timestamp=None,raw=None):
        body=raw if raw is not None else json.dumps(self.payload if payload is None else payload).encode()
        ts=str(int(time.time()) if timestamp is None else timestamp)
        return self.client.post(self.path,body,content_type="application/json",HTTP_X_API_KEY=key,HTTP_X_TIMESTAMP=ts,HTTP_X_SIGNATURE=sign(secret,ts,body))

    def test_success_and_replay(self):
        self.assertEqual(self.send().status_code,200)
        self.intent.refresh_from_db()
        first=self.intent.confirmed_at
        self.assertEqual(self.intent.state,"succeeded")
        self.assertEqual(self.intent.checkout_url,"")
        self.assertEqual(self.send().status_code,200)
        self.intent.refresh_from_db()
        self.assertEqual(self.intent.confirmed_at,first)
        self.assertEqual(PaymentWebhookEvent.objects.count(),1)
        self.assertEqual(Payment.objects.count(),0)
        self.assertEqual(Contributor.objects.count(),0)
        self.assertEqual(self.client.get("/api/v1/campaigns/uat/").json()["collected"],"0.00")

    def test_wrong_signature_key_and_expired_timestamp(self):
        self.assertEqual(self.send(secret="wrong").status_code,401)
        self.assertEqual(self.send(key="wrong").status_code,401)
        self.assertEqual(self.send(timestamp=int(time.time())-301).status_code,401)
        self.intent.refresh_from_db()
        self.assertEqual(self.intent.state,"ready")
        self.assertFalse(PaymentWebhookEvent.objects.exists())

    def test_mismatched_amount_currency_and_intent(self):
        for data in ({"amount":"6.00"},{"currency":"CDF"},{"payment_intent_id":"another"}):
            self.assertEqual(self.send({**self.payload,**data}).status_code,409)
        self.assertEqual(self.send({**self.payload,"external_reference":str(uuid.uuid4())}).status_code,404)

    def test_success_before_create_response(self):
        self.intent.state="creating"
        self.intent.provider_intent_id=None
        self.intent.save()
        self.assertEqual(self.send().status_code,200)
        self.intent.refresh_from_db()
        self.assertEqual(self.intent.state,"succeeded")
        self.assertEqual(self.intent.provider_intent_id,"intent-1")

    def test_no_downgrade_or_conflicting_success(self):
        self.assertEqual(self.send().status_code,200)
        self.assertEqual(self.send({**self.payload,"status":"failed"}).status_code,200)
        self.assertEqual(self.send({**self.payload,"transaction_id":"different"}).status_code,409)
        self.intent.refresh_from_db()
        self.assertEqual(self.intent.state,"succeeded")

    def test_non_success_keeps_open_state(self):
        self.assertEqual(self.send({**self.payload,"status":"failed"}).status_code,200)
        self.intent.refresh_from_db()
        self.assertEqual(self.intent.state,"ready")
        self.assertEqual(PaymentWebhookEvent.objects.get().provider_status,"failed")

    def test_duplicate_transaction_cannot_confirm_second_intent(self):
        self.assertEqual(self.send().status_code,200)
        second=PaymentIntent.objects.create(idempotency_key=uuid.uuid4(),scope="guest:other",campaign=self.campaign,amount=5,currency="USD",intended_reception_phone=self.campaign.reception_phone,state="ready",provider_intent_id="intent-2")
        self.assertEqual(self.send({**self.payload,"external_reference":str(second.reference),"payment_intent_id":"intent-2","payment_id":"payment-2"}).status_code,409)
        second.refresh_from_db()
        self.assertEqual(second.state,"ready")

    def test_production_and_malformed_payload(self):
        with patch.dict("os.environ",{"EPAYLINK_ENV":"prod"}):
            self.assertEqual(self.send().status_code,503)
        self.assertEqual(self.send(raw=b"{").status_code,400)
        self.assertEqual(self.send(raw=b"x"*65537).status_code,413)
        self.assertEqual(self.send({**self.payload,"transaction_id":None}).status_code,400)

    def test_rejected_intent_not_confirmed(self):
        self.intent.state="rejected"
        self.intent.save()
        self.assertEqual(self.send().status_code,409)
