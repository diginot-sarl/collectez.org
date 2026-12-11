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
