import json
from django.core.cache import cache
from django.test import Client,TestCase
from django.utils import timezone
from .models import User,Campaign,CampaignType,Contributor,Payment,PaymentIntent,Message,Organization,OrganizationMembership
import uuid

class ContributionTests(TestCase):
    def setUp(self):
        cache.clear()
        self.owner=User.objects.create_user("owner@example.org","Strong-pass-2026!",email_verified_at=timezone.now())
        self.donor=User.objects.create_user("donor@example.org","Strong-pass-2026!",email_verified_at=timezone.now())
        self.category=CampaignType.objects.create(name="Santé",slug="health")
        self.c=Campaign.objects.create(owner=self.owner,campaign_type=self.category,title="Cause",slug="cause",description="Test",goal=100,currency="USD",status="published",published_at=timezone.now(),reception_phone="+243810000000")
        self.contributor=Contributor.objects.create(campaign=self.c,user=self.donor,display_name="Private Name",anonymous=False)
        self.p=Payment.objects.create(contributor=self.contributor,amount=25,currency="USD",status="confirmed",confirmed_at=timezone.now(),provider_reference="private-provider")
        self.client=Client(enforce_csrf_checks=True)
        self.public="/api/v1/campaigns/cause/"
        self.private="/api/v1/account/contributions/"+str(self.p.reference)+"/"
        self.manage=f"/api/v1/manage/campaigns/{self.c.pk}/messages/"

    def login(self,user):
        self.client.force_login(user)
        self.token=self.client.get("/api/v1/auth/session/").json()["csrf_token"]

    def post(self,path,data):
        return self.client.post(path,json.dumps(data),content_type="application/json",HTTP_X_CSRFTOKEN=self.token)

    def test_default_privacy_and_no_sensitive_fields(self):
        row=self.client.get(self.public+"contributions/").json()["results"][0]
        self.assertEqual(set(row),{"name","amount","currency","date"})
        self.assertEqual(row["name"],"Anonyme")
        self.assertIsNone(row["amount"])

    def test_only_confirmed_matching_currency_no_uat(self):
        for status,currency in [("pending","USD"),("failed","USD"),("refunded","USD"),("confirmed","CDF")]:
            Payment.objects.create(contributor=self.contributor,amount=100,currency=currency,status=status)
        PaymentIntent.objects.create(idempotency_key=uuid.uuid4(),scope="guest:test",campaign=self.c,amount=999,currency="USD",state="succeeded")
        self.assertEqual(self.client.get(self.public+"contributions/").json()["count"],1)

    def test_public_preferences_per_payment(self):
        other=Payment.objects.create(contributor=self.contributor,amount=10,currency="USD",status="confirmed")
        self.login(self.donor)
        self.assertEqual(self.post(self.private,{"public_name":"Merci","hide_amount":False}).status_code,200)
        self.p.refresh_from_db()
        other.refresh_from_db()
        self.assertEqual(self.p.public_name,"Merci")
        self.assertTrue(other.hide_amount)
        rows=self.client.get(self.public+"contributions/?sort=amount").json()["results"]
        self.assertEqual(rows[0]["amount"],"25.00")
        self.assertEqual(rows[0]["name"],"Merci")
        self.assertIsNone(rows[1]["amount"])

    def test_hidden_amount_never_used_for_sort(self):
        self.p.public_name="Older"
        self.p.save()
        Payment.objects.create(contributor=self.contributor,amount=1,currency="USD",status="confirmed",public_name="Newer")
        rows=self.client.get(self.public+"contributions/?sort=amount").json()["results"]
        self.assertEqual([r["name"] for r in rows],["Newer","Older"])

    def test_private_receipt_isolation(self):
        self.assertEqual(self.client.get(self.private).status_code,401)
        self.login(self.owner)
        self.assertEqual(self.client.get(self.private).status_code,404)
        self.login(self.donor)
        row=self.client.get(self.private).json()
        self.assertEqual(row["amount"],"25.00")
        self.assertNotIn("provider_reference",row)

    def test_message_moderation_and_edit(self):
        self.login(self.donor)
        r=self.post(self.private+"message/",{"text":"Courage !"})
        self.assertEqual(r.status_code,200,r.content)
        m=Message.objects.get(payment=self.p)
        self.assertFalse(m.approved)
        self.assertEqual(self.client.get(self.public+"messages/").json()["count"],0)
        self.assertEqual(self.post(self.manage+str(m.pk)+"/",{"approved":True}).status_code,404)
        self.login(self.owner)
        self.assertEqual(self.post(self.manage+str(m.pk)+"/",{"approved":True}).status_code,200)
        self.assertEqual(self.client.get(self.public+"messages/").json()["results"][0]["text"],"Courage !")
        self.login(self.donor)
        self.assertEqual(self.post(self.private+"message/",{"text":"Nouveau message"}).status_code,200)
        self.assertEqual(self.client.get(self.public+"messages/").json()["count"],0)
        self.assertEqual(self.post(self.private+"message/",{"text":""}).status_code,200)
        self.assertFalse(Message.objects.filter(payment=self.p).exists())

    def test_refunded_contribution_and_message_hidden(self):
        Message.objects.create(payment=self.p,campaign=self.c,text="Support",approved=True)
        self.p.status="refunded"
        self.p.save(update_fields=["status"])
        self.assertEqual(self.client.get(self.public+"contributions/").json()["count"],0)
        self.assertEqual(self.client.get(self.public+"messages/").json()["count"],0)
        self.login(self.donor)
        self.assertEqual(self.post(self.private+"message/",{"text":"Test"}).status_code,409)

    def test_closed_campaign_not_public(self):
        self.c.status="closed"
        self.c.save(update_fields=["status"])
        for endpoint in ("contributions/","messages/"):
            self.assertEqual(self.client.get(self.public+endpoint).status_code,404)

    def test_pagination(self):
        Payment.objects.bulk_create([Payment(contributor=self.contributor,amount=1,currency="USD",status="confirmed") for _ in range(21)])
        first=self.client.get(self.public+"contributions/").json()
        self.assertEqual(first["count"],22)
        self.assertEqual(len(first["results"]),20)
        self.assertEqual(len(self.client.get(self.public+"contributions/?page=2").json()["results"]),2)

    def test_csrf_and_unverified(self):
        self.login(self.donor)
        self.assertEqual(self.client.post(self.private+"message/",{},content_type="application/json").status_code,403)
        self.donor.email_verified_at=None
        self.donor.save(update_fields=["email_verified_at"])
        self.assertEqual(self.post(self.private+"message/",{"text":"Test"}).status_code,403)

    def test_organization_viewer_cannot_moderate(self):
        org=Organization.objects.create(name="Org",created_by=self.owner)
        OrganizationMembership.objects.create(organization=org,user=self.owner,role="owner")
        OrganizationMembership.objects.create(organization=org,user=self.donor,role="viewer")
        self.c.organization=org
        self.c.save(update_fields=["organization"])
        m=Message.objects.create(payment=self.p,campaign=self.c,text="Support")
        self.login(self.donor)
        self.assertEqual(self.client.get(self.manage).status_code,404)
        self.assertEqual(self.post(self.manage+str(m.pk)+"/",{"approved":True}).status_code,404)
