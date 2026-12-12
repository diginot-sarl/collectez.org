import json
import uuid
from unittest.mock import patch
from django.core.cache import cache
from django.test import Client,TestCase
from django.utils import timezone
from .models import Campaign,CampaignType,PaymentIntent,Payment,Contributor,User
from .epaylink import EpaylinkUnavailable,EpaylinkRejected

class CheckoutTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user=User.objects.create_user("owner@example.org","test-password-2026")
        category=CampaignType.objects.create(name="Santé",slug="health")
        self.c=Campaign.objects.create(owner=self.user,campaign_type=category,title="Test",slug="sandbox",
            description="UAT",goal=100,currency="USD",status="published",published_at=timezone.now(),reception_phone="+243810000000")
        self.env=patch.dict("os.environ",{"EPAYLINK_ENV":"uat","EPAYLINK_UAT_ENABLED":"1",
            "EPAYLINK_UAT_CAMPAIGN_SLUGS":"sandbox","EPAYLINK_KEY_ID":"fake","EPAYLINK_SECRET_KEY":"fake-secret"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.remote=patch("core.payment_intents.EpaylinkClient.create_intent",side_effect=self.provider)
        self.call=self.remote.start()
        self.addCleanup(self.remote.stop)
        self.client=Client(enforce_csrf_checks=True)
        self.path="/api/v1/checkout/sandbox/"
        self.key=str(uuid.uuid4())
        self.bootstrap(self.client)

    def provider(self,reference,amount,currency):
        self.assertTrue(PaymentIntent.objects.filter(reference=reference,state="creating").exists())
        return {"id":"intent-"+reference,"external_reference":reference,"amount":str(amount),"currency":currency,
            "status":"pending","checkout_url":"https://checkout-uat.epaie.link/?q=sandbox&sig=test"}

    def bootstrap(self,client):
        token=client.get("/api/v1/auth/session/").json()["csrf_token"]
        self.assertEqual(client.get(self.path).status_code,200)
        return token

    def post(self,amount="5.00",key=None,client=None,csrf=True,extra=None):
        client=client or self.client
        token=client.get("/api/v1/auth/session/").json()["csrf_token"]
        headers={"HTTP_IDEMPOTENCY_KEY":key or self.key}
        if csrf:
            headers["HTTP_X_CSRFTOKEN"]=token
        return client.post(self.path,json.dumps({"amount":amount,**(extra or {})}),content_type="application/json",**headers)

    def test_guest_reservation_before_remote_and_replay(self):
        a=self.post()
        self.assertEqual(a.status_code,201,a.content)
        b=self.post()
        self.assertEqual(b.status_code,200,b.content)
        self.assertEqual(a.json(),b.json())
        self.assertEqual(self.call.call_count,1)
        row=PaymentIntent.objects.get()
        self.assertIsNone(row.user)
        self.assertEqual(row.intended_reception_phone,self.c.reception_phone)
        self.assertNotIn("intended_reception_phone",a.json())
        self.assertNotIn("provider_intent_id",a.json())
        self.assertEqual(Payment.objects.count(),0)
        self.assertEqual(Contributor.objects.count(),0)
        self.assertEqual(self.client.get("/api/v1/campaigns/sandbox/").json()["collected"],"0.00")

    def test_authenticated_scope(self):
        self.client.force_login(self.user)
        r=self.post()
        self.assertEqual(r.status_code,201,r.content)
        self.assertEqual(PaymentIntent.objects.get().user,self.user)

    def test_same_key_different_amount_and_new_key_blocked(self):
        self.assertEqual(self.post().status_code,201)
        self.assertEqual(self.post("6.00").status_code,409)
        self.assertEqual(self.post(key=str(uuid.uuid4())).status_code,409)
        self.assertEqual(self.call.call_count,1)

    def test_other_session_cannot_read_or_replay(self):
        r=self.post()
        self.assertEqual(r.status_code,201)
        other=Client(enforce_csrf_checks=True)
        self.bootstrap(other)
        url="/api/v1/payment-intents/"+r.json()["reference"]+"/"
        self.assertEqual(self.client.get(url).status_code,200)
        self.assertEqual(other.get(url).status_code,404)
        self.assertEqual(self.post(client=other).status_code,409)
        self.assertEqual(self.call.call_count,1)

    def test_timeout_is_uncertain_no_retry(self):
        self.call.side_effect=EpaylinkUnavailable("timeout")
        r=self.post()
        self.assertEqual(r.status_code,202)
        self.assertEqual(r.json()["state"],"uncertain")
        self.assertNotIn("checkout_url",r.json())
        self.assertEqual(self.post().status_code,202)
        self.assertEqual(self.post(key=str(uuid.uuid4())).status_code,409)
        self.assertEqual(self.call.call_count,1)

    def test_crash_reservation_does_not_retry(self):
        from .payment_intents import donor_scope
        session=self.client.session
        import hashlib
        PaymentIntent.objects.create(campaign=self.c,scope="guest:"+hashlib.sha256(session.session_key.encode()).hexdigest(),
            idempotency_key=self.key,amount=5,currency="USD",intended_reception_phone=self.c.reception_phone)
        self.assertEqual(self.post().status_code,202)
        self.call.assert_not_called()

    def test_provider_rejection_and_fresh_attempt(self):
        self.call.side_effect=EpaylinkRejected(401)
        self.assertEqual(self.post().status_code,502)
        self.assertEqual(self.post().status_code,502)
        self.assertEqual(self.call.call_count,1)
        self.call.side_effect=self.provider
        self.assertEqual(self.post(key=str(uuid.uuid4())).status_code,201)

    def test_disabled_and_production_blocked(self):
        for overrides in ({"EPAYLINK_UAT_ENABLED":"0"},{"EPAYLINK_ENV":"prod"},{"EPAYLINK_UAT_CAMPAIGN_SLUGS":"other"}):
            with patch.dict("os.environ",overrides):
                self.assertEqual(self.post().status_code,503)
        self.call.assert_not_called()

    def test_closed_campaign_no_new_intent_or_url(self):
        r=self.post()
        self.c.status="closed"
        self.c.save(update_fields=["status"])
        self.assertEqual(self.post(key=str(uuid.uuid4())).status_code,404)
        data=self.client.get("/api/v1/payment-intents/"+r.json()["reference"]+"/").json()
        self.assertNotIn("checkout_url",data)
        self.assertEqual(self.call.call_count,1)

    def test_validation_and_csrf(self):
        for amount in ("0","1.001","NaN","-5"):
            self.assertEqual(self.post(amount).status_code,400)
        self.assertEqual(self.post(key="invalid").status_code,400)
        self.assertEqual(self.post(csrf=False).status_code,403)
        self.call.assert_not_called()

    def test_guest_bootstrap_required(self):
        other=Client(enforce_csrf_checks=True)
        self.assertEqual(self.post(client=other).status_code,409)
        self.call.assert_not_called()

    def test_currency_and_destination_cannot_be_overridden(self):
        r=self.post(extra={"currency":"CDF","reception_phone":"+243820000000","status":"confirmed"})
        self.assertEqual(r.status_code,201)
        row=PaymentIntent.objects.get()
        self.assertEqual(row.currency,"USD")
        self.assertEqual(row.intended_reception_phone,self.c.reception_phone)
        self.assertEqual(row.state,"ready")

    def test_launch_is_single_use_and_private(self):
        r=self.post()
        self.assertEqual(r.status_code,201)
        self.assertNotIn("checkout_url",r.json())
        ref=r.json()["reference"]
        url="/api/v1/payment-intents/"+ref+"/launch/"
        other=Client(enforce_csrf_checks=True)
        token=self.bootstrap(other)
        self.assertEqual(other.post(url,{},HTTP_X_CSRFTOKEN=token).status_code,404)
        self.assertEqual(self.client.post(url,{}).status_code,403)
        token=self.client.get("/api/v1/auth/session/").json()["csrf_token"]
        result=self.client.post(url,{},HTTP_X_CSRFTOKEN=token)
        self.assertEqual(result.status_code,200,result.content)
        self.assertEqual(result.json()["state"],"uncertain")
        self.assertIn("checkout_url",result.json())
        self.assertEqual(self.client.post(url,{},HTTP_X_CSRFTOKEN=token).status_code,409)
        self.assertNotIn("checkout_url",self.client.get("/api/v1/payment-intents/"+ref+"/").json())
        self.assertEqual(self.post(key=str(uuid.uuid4())).status_code,409)
        self.assertEqual(self.call.call_count,1)

    def test_bootstrap_recovers_open_intent(self):
        r=self.post()
        active=self.client.get(self.path).json()["active_intent"]
        self.assertEqual(active["reference"],r.json()["reference"])
        self.assertNotIn("checkout_url",active)
