from django.test import TestCase,Client
from django.utils import timezone
from django.core.cache import cache
from .models import User,Campaign,CampaignType,Organization,Contributor,Payment,Notification

class SeoPrivacyTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user=User.objects.create_user("one@example.org","Strong-pass-2026!")
        self.other=User.objects.create_user("two@example.org","Strong-pass-2026!")
        self.cat=CampaignType.objects.create(name="Santé",slug="sante")
        self.org=Organization.objects.create(name="Solidarité",handle="solidarite",created_by=self.user)
        self.c=Campaign.objects.create(owner=self.user,campaign_type=self.cat,organization=self.org,title="Cause",slug="public-cause",description="Texte privé de test",goal=100,currency="USD",status="published",published_at=timezone.now(),reception_phone="+243810000000")
        for status in ("draft","closed","suspended","discarded"):
            Campaign.objects.create(owner=self.other,campaign_type=self.cat,title=status,slug=status,goal=10,currency="USD",status=status)
        self.client=Client(enforce_csrf_checks=True)
        self.path="/api/v1/account/data-export/"

    def test_sitemap_only_published_and_public_fields(self):
        response=self.client.get("/api/v1/seo/urls/")
        self.assertEqual(response.status_code,200)
        data=response.json()
        self.assertEqual(len(data["campaigns"]),1)
        self.assertEqual(data["campaigns"][0]["slug"],"public-cause")
        self.assertEqual(data["campaigns"][0]["organization_handle"],"solidarite")
        self.assertEqual(data["organizations"],["solidarite"])
        self.assertNotIn("reception_phone",response.content.decode())
        self.assertNotIn("Texte privé",response.content.decode())

    def test_export_password_csrf_and_isolation(self):
        self.assertEqual(self.client.get(self.path).status_code,405)
        token=self.client.get("/api/v1/auth/session/").json()["csrf_token"]
        self.assertEqual(self.client.post(self.path,{"password":"Strong-pass-2026!"},content_type="application/json",HTTP_X_CSRFTOKEN=token).status_code,401)
        self.client.force_login(self.user)
        token=self.client.get("/api/v1/auth/session/").json()["csrf_token"]
        self.assertEqual(self.client.post(self.path,{"password":"wrong"},content_type="application/json",HTTP_X_CSRFTOKEN=token).status_code,403)
        self.assertEqual(self.client.post(self.path,{"password":"Strong-pass-2026!"},content_type="application/json").status_code,403)
        p=Payment.objects.create(contributor=Contributor.objects.create(campaign=self.c,user=self.user),amount=10,currency="USD")
        other=Payment.objects.create(contributor=Contributor.objects.create(campaign=self.c,user=self.other),amount=20,currency="USD")
        Notification.objects.create(user=self.other,text="PRIVATE OTHER")
        response=self.client.post(self.path,{"password":"Strong-pass-2026!"},content_type="application/json",HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code,200,response.content)
        self.assertIn("no-store",response["Cache-Control"])
        data=response.json()
        self.assertEqual(data["profile"]["email"],self.user.email)
        self.assertEqual([r["contribution_code"] for r in data["contributions"]],[p.contribution_code])
        self.assertNotIn(other.contribution_code,response.content.decode())
        self.assertNotIn("PRIVATE OTHER",response.content.decode())
        self.assertNotIn("password",data["profile"])
        self.assertNotIn("provider_reference",data["contributions"][0])
        self.assertEqual(data["personal_campaigns"],[])
