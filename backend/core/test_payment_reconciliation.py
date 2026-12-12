import uuid
from datetime import timedelta
from unittest.mock import patch
from django.core.cache import cache
from django.core.management import call_command
from django.test import Client, TestCase, TransactionTestCase, skipUnlessDBFeature
from django.utils import timezone
from django.db import connection, close_old_connections, connections
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from .models import User, Campaign, CampaignType, PaymentIntent, PaymentReconciliation, Payment
from .epaylink import EpaylinkUnavailable
from .payment_reconciliation import reconcile, ReconcileError
from .payment_intents import reserve, IntentConflict

ENV={"EPAYLINK_ENV":"uat","EPAYLINK_UAT_ENABLED":"1","EPAYLINK_UAT_CAMPAIGN_SLUGS":"uat","EPAYLINK_KEY_ID":"fake","EPAYLINK_SECRET_KEY":"fake-secret","EPAYLINK_UAT_TERMINAL_STATES_VERIFIED":"0"}

def campaign():
    user=User.objects.create_user("owner@example.org","Strong-pass-2026!")
    category=CampaignType.objects.create(name="Santé",slug="health")
    return Campaign.objects.create(owner=user,campaign_type=category,title="Test",slug="uat",description="Test",goal=100,currency="USD",status="published",published_at=timezone.now(),reception_phone="+243810000000")

class ReconciliationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.c=campaign()
        self.row=PaymentIntent.objects.create(idempotency_key=uuid.uuid4(),scope="user:"+str(self.c.owner_id),user=self.c.owner,campaign=self.c,amount=5,currency="USD",intended_reception_phone=self.c.reception_phone,state="ready",provider_intent_id="intent-1",checkout_url="https://checkout-uat.epaie.link/?q=test")
        self.payload={"id":"intent-1","external_reference":str(self.row.reference),"amount":"5.00","currency":"USD","status":"pending"}
        p=patch.dict("os.environ",ENV)
        p.start()
        self.addCleanup(p.stop)
        p=patch("core.payment_reconciliation.client_for_existing")
        self.provider=p.start().return_value
        self.addCleanup(p.stop)
        self.provider.get_intent.return_value=self.payload
        self.client=Client(enforce_csrf_checks=True)
        self.client.force_login(self.c.owner)
        self.token=self.client.get("/api/v1/auth/session/").json()["csrf_token"]
        self.url="/api/v1/payment-intents/"+str(self.row.reference)+"/"

    def success(self):
        return {**self.payload,"status":"succeeded","transaction_id":"txn-1","payment_id":"pay-1"}

    def test_confirm_by_get_and_isolate_uat(self):
        self.provider.get_intent.return_value=self.success()
        r=self.client.post(self.url+"reconcile/",{},HTTP_X_CSRFTOKEN=self.token)
        self.assertEqual(r.status_code,200,r.content)
        self.row.refresh_from_db()
        self.assertEqual(self.row.state,"succeeded")
        self.assertEqual(self.row.checkout_url,"")
        self.assertEqual(self.row.provider_transaction_id,"txn-1")
        self.assertEqual(Payment.objects.count(),0)
        self.assertEqual(PaymentReconciliation.objects.filter(intent=self.row,outcome="confirmed").count(),1)

    def test_mismatch_does_not_confirm(self):
        self.provider.get_intent.return_value={**self.success(),"amount":"6.00"}
        with self.assertRaises(ReconcileError):
            reconcile(self.row.pk)
        self.row.refresh_from_db()
        self.assertEqual(self.row.state,"ready")

    def test_pending_never_expires_by_local_clock(self):
        PaymentIntent.objects.filter(pk=self.row.pk).update(created_at=timezone.now()-timedelta(days=20))
        self.assertEqual(reconcile(self.row.pk).state,"ready")

    def test_terminal_disabled_by_default(self):
        self.provider.get_intent.return_value={**self.payload,"status":"failed"}
        self.assertEqual(reconcile(self.row.pk).state,"uncertain")
        self.row.refresh_from_db()
        self.assertEqual(self.row.provider_status,"failed")
        self.assertEqual(self.row.checkout_url,"")

    def test_verified_terminal_releases_reservation(self):
        self.provider.get_intent.return_value={**self.payload,"status":"expired"}
        with patch.dict("os.environ",{"EPAYLINK_UAT_TERMINAL_STATES_VERIFIED":"1"}):
            self.assertEqual(reconcile(self.row.pk).state,"expired")
        other,fresh,_=reserve(self.c,self.row.scope,self.c.owner,uuid.uuid4(),self.row.amount)
        self.assertTrue(fresh)
        self.assertNotEqual(other.pk,self.row.pk)

    def test_cancel_requires_second_get_and_is_single_use(self):
        self.provider.get_intent.side_effect=[self.payload,{**self.payload,"status":"cancelled"}]
        with patch.dict("os.environ",{"EPAYLINK_UAT_TERMINAL_STATES_VERIFIED":"1"}):
            self.assertEqual(reconcile(self.row.pk,"cancel").state,"cancelled")
        self.provider.cancel_intent.assert_called_once_with("intent-1")
        self.assertEqual(self.provider.get_intent.call_count,2)
        self.assertEqual(reconcile(self.row.pk,"cancel").state,"cancelled")
        self.provider.cancel_intent.assert_called_once()

    def test_cancel_timeout_cannot_relaunch_or_repeat(self):
        self.provider.cancel_intent.side_effect=EpaylinkUnavailable("timeout")
        with self.assertRaises(ReconcileError):
            reconcile(self.row.pk,"cancel")
        self.row.refresh_from_db()
        self.assertEqual(self.row.state,"uncertain")
        self.assertEqual(self.row.checkout_url,"")
        self.assertEqual(self.client.post(self.url+"launch/",{},HTTP_X_CSRFTOKEN=self.token).status_code,409)
        PaymentIntent.objects.filter(pk=self.row.pk).update(last_checked_at=timezone.now()-timedelta(minutes=2))
        with self.assertRaises(ReconcileError):
            reconcile(self.row.pk,"cancel")
        self.provider.cancel_intent.assert_called_once()

    def test_already_successful_not_cancelled(self):
        self.provider.get_intent.return_value=self.success()
        self.assertEqual(reconcile(self.row.pk,"cancel").state,"succeeded")
        self.provider.cancel_intent.assert_not_called()

    def test_cooldown(self):
        reconcile(self.row.pk)
        with self.assertRaises(ReconcileError):
            reconcile(self.row.pk)
        self.provider.get_intent.assert_called_once()

    def test_access_and_csrf(self):
        self.assertEqual(self.client.post(self.url+"reconcile/",{}).status_code,403)
        other=User.objects.create_user("other@example.org","Strong-pass-2026!")
        self.client.force_login(other)
        token=self.client.get("/api/v1/auth/session/").json()["csrf_token"]
        self.assertEqual(self.client.post(self.url+"cancel/",{},HTTP_X_CSRFTOKEN=token).status_code,404)
        self.provider.get_intent.assert_not_called()

    def test_missing_provider_id_requires_manual_recovery(self):
        PaymentIntent.objects.filter(pk=self.row.pk).update(provider_intent_id=None,state="creating",created_at=timezone.now()-timedelta(minutes=3))
        with self.assertRaises(ReconcileError):
            reconcile(self.row.pk)
        call_command("reconcile_payment_intents",reference=str(self.row.reference),provider_id="intent-1")
        self.row.refresh_from_db()
        self.assertEqual(self.row.provider_intent_id,"intent-1")
        self.assertEqual(self.row.state,"uncertain")

    def test_webhook_race_does_not_downgrade(self):
        def response(*args):
            PaymentIntent.objects.filter(pk=self.row.pk).update(state="succeeded",provider_transaction_id="txn-1",provider_payment_id="pay-1",confirmed_at=timezone.now(),checkout_url="")
            return {**self.payload,"status":"failed"}
        self.provider.get_intent.side_effect=response
        with patch.dict("os.environ",{"EPAYLINK_UAT_TERMINAL_STATES_VERIFIED":"1"}):
            self.assertEqual(reconcile(self.row.pk).state,"succeeded")

class ConcurrentReservationTests(TransactionTestCase):
    @skipUnlessDBFeature("has_select_for_update")
    def test_two_keys_same_scope_only_one_reservation(self):
        c=campaign()
        barrier=Barrier(2)
        def worker():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                _,fresh,_=reserve(c,"user:"+str(c.owner_id),None,uuid.uuid4(),5)
                return fresh
            except IntentConflict:
                return False
            finally:
                connections.close_all()
        with patch.dict("os.environ",ENV),ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(worker) for _ in range(2)]
            self.assertEqual(sorted(f.result(timeout=20) for f in futures),[False,True])
        self.assertEqual(PaymentIntent.objects.count(),1)
