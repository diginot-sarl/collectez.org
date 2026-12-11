from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from .models import User, Campaign, CampaignType, Organization, OrganizationMembership, Contributor, Payment
from .services import publish_campaign

class CampaignTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner@example.com", "test-password-123")
        self.other = User.objects.create_user("other@example.com", "test-password-123")
        self.category = CampaignType.objects.create(name="Solidarité", slug="solidarite")
        self.campaign = Campaign.objects.create(owner=self.owner, campaign_type=self.category,
            title="Une cause", slug="une-cause", description="Description", goal=100, currency="USD")

    def test_publication_requires_phone(self):
        with self.assertRaises(ValidationError):
            publish_campaign(self.campaign.pk, self.owner)

    def test_other_user_cannot_publish(self):
        with self.assertRaises(PermissionDenied):
            publish_campaign(self.campaign.pk, self.other)

    def test_org_roles(self):
        org = Organization.objects.create(name="Organisation", created_by=self.owner)
        OrganizationMembership.objects.create(organization=org, user=self.other, role="viewer")
        self.campaign.organization = org
        self.campaign.reception_phone = "+243810000000"
        self.campaign.save()
        with self.assertRaises(PermissionDenied):
            publish_campaign(self.campaign.pk, self.other)

    def test_public_total_only_confirmed(self):
        self.campaign.reception_phone = "+243810000000"
        self.campaign.save()
        publish_campaign(self.campaign.pk, self.owner)
        contributor = Contributor.objects.create(campaign=self.campaign)
        Payment.objects.create(contributor=contributor, amount=10, currency="USD", status="confirmed")
        Payment.objects.create(contributor=contributor, amount=90, currency="USD", status="pending")
        response = self.client.get("/api/v1/campaigns/une-cause/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["collected"], "10.00")
        self.assertNotIn("reception_phone", response.json())

    def test_health(self):
        response = self.client.get("/api/v1/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_draft_is_not_public(self):
        self.assertEqual(self.client.get("/api/v1/campaigns/une-cause/").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/campaigns/").json()["count"], 0)

    def test_wrong_currency_is_not_counted(self):
        self.campaign.reception_phone = "+243810000000"
        self.campaign.save()
        publish_campaign(self.campaign.pk, self.owner)
        contributor = Contributor.objects.create(campaign=self.campaign)
        Payment.objects.create(contributor=contributor, amount=100, currency="CDF", status="confirmed")
        response = self.client.get("/api/v1/campaigns/une-cause/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["collected"], "0.00")

    def test_closed_campaign_is_not_public(self):
        self.campaign.status = Campaign.Status.CLOSED
        self.campaign.save()
        self.assertEqual(self.client.get("/api/v1/campaigns/une-cause/").status_code, 404)

    def publish(self, campaign=None):
        campaign = campaign or self.campaign
        campaign.reception_phone = "+243810000000"
        campaign.save()
        return publish_campaign(campaign.pk, self.owner)

    def test_catalog_search_and_category(self):
        self.publish()
        other = CampaignType.objects.create(name="Éducation", slug="education")
        self.publish(Campaign.objects.create(owner=self.owner, campaign_type=other,
            title="Une école", slug="une-ecole", description="Soutenir les enfants", goal=100, currency="CDF"))
        self.assertEqual(self.client.get("/api/v1/campaigns/", {"q":"école"}).json()["count"], 1)
        self.assertEqual(self.client.get("/api/v1/campaigns/", {"category":"solidarite"}).json()["results"][0]["slug"], "une-cause")
        self.assertEqual(self.client.get("/api/v1/campaigns/", {"q":"introuvable"}).json()["count"], 0)

    def test_active_categories(self):
        CampaignType.objects.create(name="Inactive", slug="inactive", active=False)
        response = self.client.get("/api/v1/categories/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["slug"] for row in response.json()], ["solidarite"])

    def test_contributor_count_only_distinct_confirmed_same_currency(self):
        self.publish()
        first = Contributor.objects.create(campaign=self.campaign)
        second = Contributor.objects.create(campaign=self.campaign)
        for amount, currency, status, contributor in [
            (10, "USD", "confirmed", first), (15, "USD", "confirmed", first),
            (99, "USD", "pending", second), (50, "CDF", "confirmed", second),
        ]:
            Payment.objects.create(contributor=contributor, amount=amount, currency=currency, status=status)
        row = self.client.get("/api/v1/campaigns/une-cause/").json()
        self.assertEqual(row["contributor_count"], 1)
        self.assertEqual(row["collected"], "25.00")

    def test_catalog_pagination(self):
        for i in range(25):
            self.publish(Campaign.objects.create(owner=self.owner, campaign_type=self.category,
                title=f"Cause {i}", slug=f"cause-{i}", description="Description", goal=100, currency="CDF"))
        first = self.client.get("/api/v1/campaigns/").json()
        self.assertEqual(first["count"], 25)
        self.assertEqual(len(first["results"]), 24)
        self.assertEqual(len(self.client.get("/api/v1/campaigns/", {"page":2}).json()["results"]), 1)
