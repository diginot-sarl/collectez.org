from unittest.mock import patch
from django.contrib.admin.sites import site
from django.db import IntegrityError, transaction
from django.test import Client, TestCase, RequestFactory
from django.utils import timezone
from .models import User, CampaignType, Campaign, Contributor, Payment
from .contribution_codes import generate_numeric_contribution_code

class ContributionCodeTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user("donor@example.org","Strong-pass-2026!",email_verified_at=timezone.now())
        self.category=CampaignType.objects.create(name="Santé",slug="health")
        self.campaign=Campaign.objects.create(owner=self.user,campaign_type=self.category,title="Cause",slug="cause",description="Test",goal=100,currency="USD",status="published",published_at=timezone.now(),reception_phone="+243810000000")
        self.contributor=Contributor.objects.create(campaign=self.campaign,user=self.user)
        self.payment=Payment.objects.create(contributor=self.contributor,amount=25,currency="USD",status="confirmed",confirmed_at=timezone.now())
        self.url="/api/v1/account/contributions/"+str(self.payment.reference)+"/"

    def test_format_and_distinct_codes(self):
        codes=[generate_numeric_contribution_code() for _ in range(100)]
        for code in codes+[self.payment.contribution_code]:
            self.assertRegex(code,r"^[1-9][0-9]{9}$")
            self.assertEqual(len(code),10)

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
        for p in payments:
            self.assertRegex(p.contribution_code,r"^[1-9][0-9]{9}$")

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
        qs,_=model_admin.get_search_results(request,Payment.objects.all(),self.payment.contribution_code)
        self.assertEqual(list(qs.values_list("pk",flat=True)),[self.payment.pk])
        self.assertFalse(model_admin.has_change_permission(request,self.payment))
        self.assertFalse(model_admin.has_delete_permission(request,self.payment))

    def test_generated_collision_retried(self):
        replacement="1234567890" if self.payment.contribution_code!="1234567890" else "9876543210"
        with patch("core.models.generate_numeric_contribution_code",side_effect=[self.payment.contribution_code,replacement]):
            row=Payment.objects.create(contributor=self.contributor,amount=10,currency="USD")
        self.assertEqual(row.contribution_code,replacement)
        self.assertEqual(Payment.objects.count(),2)

    def test_database_rejects_non_numeric_or_wrong_length(self):
        for code in ("CLT-123456","123456789","0123456789","123456789A"):
            with self.subTest(code=code),self.assertRaises(IntegrityError),transaction.atomic():
                Payment.objects.create(contributor=self.contributor,amount=10,currency="USD",contribution_code=code)

