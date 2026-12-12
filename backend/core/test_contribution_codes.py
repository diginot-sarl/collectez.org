import re
from django.contrib.admin.sites import site
from django.db import IntegrityError, transaction
from django.test import Client, TestCase, RequestFactory
from django.utils import timezone
from .models import User, CampaignType, Campaign, Contributor, Payment
from .contribution_codes import generate_contribution_code

class ContributionCodeTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user("donor@example.org","Strong-pass-2026!",email_verified_at=timezone.now())
        self.category=CampaignType.objects.create(name="Santé",slug="health")
        self.campaign=Campaign.objects.create(owner=self.user,campaign_type=self.category,title="Cause",slug="cause",description="Test",goal=100,currency="USD",status="published",published_at=timezone.now(),reception_phone="+243810000000")
        self.contributor=Contributor.objects.create(campaign=self.campaign,user=self.user)
        self.payment=Payment.objects.create(contributor=self.contributor,amount=25,currency="USD",status="confirmed",confirmed_at=timezone.now())
        self.url="/api/v1/account/contributions/"+str(self.payment.reference)+"/"

    def test_format_and_distinct_codes(self):
        codes=[generate_contribution_code() for _ in range(100)]
        self.assertEqual(len(set(codes)),100)
        for code in codes+[self.payment.contribution_code]:
            self.assertRegex(code,r"^CLT-(?:[0-9A-HJKMNP-TV-Z]{4}-){2}[0-9A-HJKMNP-TV-Z]{4}$")
            self.assertEqual(len(code),18)
            self.assertFalse(set(code[4:]) & set("ILOU"))

    def test_database_uniqueness(self):
        with self.assertRaises(IntegrityError),transaction.atomic():
            Payment.objects.create(contributor=self.contributor,amount=10,currency="USD",contribution_code=self.payment.contribution_code)

    def test_persists_after_status_changes(self):
        code=self.payment.contribution_code
        self.payment.status="refunded"
        self.payment.save(update_fields=["status"])
        self.payment.refresh_from_db()
        self.assertEqual(self.payment.contribution_code,code)

    def test_bulk_creation(self):
        payments=Payment.objects.bulk_create([Payment(contributor=self.contributor,amount=1,currency="USD") for _ in range(3)])
        self.assertEqual(len({p.contribution_code for p in payments}),3)
        self.assertTrue(all(p.contribution_code.startswith("CLT-") for p in payments))

    def test_private_api_and_no_public_disclosure(self):
        c=Client()
        c.force_login(self.user)
        self.assertEqual(c.get(self.url).json()["contribution_code"],self.payment.contribution_code)
        self.assertEqual(c.get("/api/v1/account/contributions/").json()["results"][0]["contribution_code"],self.payment.contribution_code)
        self.assertNotIn(self.payment.contribution_code,c.get("/api/v1/campaigns/cause/contributions/").content.decode())
        other=User.objects.create_user("other@example.org","Strong-pass-2026!")
        c.force_login(other)
        self.assertEqual(c.get(self.url).status_code,404)

    def test_admin_exact_search_and_read_only(self):
        staff=User.objects.create_superuser("admin@example.org","Strong-pass-2026!")
        request=RequestFactory().get("/admin/core/payment/")
        request.user=staff
        model_admin=site._registry[Payment]
        qs,_=model_admin.get_search_results(request,Payment.objects.all(),self.payment.contribution_code.lower())
        self.assertEqual(list(qs.values_list("pk",flat=True)),[self.payment.pk])
        self.assertFalse(model_admin.has_change_permission(request,self.payment))
        self.assertFalse(model_admin.has_delete_permission(request,self.payment))
