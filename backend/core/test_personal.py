from io import BytesIO
from tempfile import TemporaryDirectory
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.files.storage import default_storage
from django.test import TestCase, Client, override_settings
from PIL import Image
from .models import User, Campaign, CampaignType, Contributor, Payment, Organization

class PersonalTests(TestCase):
    def setUp(self):
        cache.clear()
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        setting=override_settings(MEDIA_ROOT=self.tmp.name)
        setting.enable()
        self.addCleanup(setting.disable)
        self.user=User.objects.create_user("one@example.org","Strong-pass-2026!")
        self.other=User.objects.create_user("two@example.org","Strong-pass-2026!")
        self.client=Client(enforce_csrf_checks=True)
        self.client.force_login(self.user)
        self.csrf=self.client.get("/api/v1/auth/session/").json()["csrf_token"]
        self.base="/api/v1/account/"
        self.category=CampaignType.objects.create(name="Santé",slug="health")

    def photo(self):
        buf=BytesIO()
        Image.new("RGB",(1000,700),(30,60,90)).save(buf,"PNG")
        return SimpleUploadedFile("avatar.png",buf.getvalue(),content_type="image/png")

    def test_avatar_is_private_webp(self):
        r=self.client.post(self.base+"avatar/",{"image":self.photo()},HTTP_X_CSRFTOKEN=self.csrf)
        self.assertEqual(r.status_code,200,r.content)
        self.assertTrue(r.json()["user"]["has_avatar"])
        r=self.client.get(self.base+"avatar/")
        self.assertEqual(r["Content-Type"],"image/webp")
        self.assertIn("no-store",r["Cache-Control"])
        with Image.open(BytesIO(b"".join(r.streaming_content))) as img:
            self.assertEqual(img.format,"WEBP")
            self.assertLessEqual(max(img.size),512)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.base+"avatar/").status_code,404)

    def test_replace_and_delete_avatar(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.client.post(self.base+"avatar/",{"image":self.photo()},HTTP_X_CSRFTOKEN=self.csrf).status_code,200)
        self.user.refresh_from_db()
        old=self.user.avatar_key
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.client.post(self.base+"avatar/",{"image":self.photo()},HTTP_X_CSRFTOKEN=self.csrf).status_code,200)
        self.assertFalse(default_storage.exists(old))
        self.user.refresh_from_db()
        key=self.user.avatar_key
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.client.delete(self.base+"avatar/",HTTP_X_CSRFTOKEN=self.csrf).status_code,200)
        self.assertFalse(default_storage.exists(key))
        self.assertEqual(self.client.get(self.base+"avatar/").status_code,404)

    def test_invalid_avatar_and_csrf(self):
        self.assertEqual(self.client.post(self.base+"avatar/",{"image":self.photo()}).status_code,403)
        self.assertEqual(self.client.post(self.base+"avatar/",{"image":SimpleUploadedFile("bad.png",b"not image")},HTTP_X_CSRFTOKEN=self.csrf).status_code,400)

    def campaign(self,owner,slug,organization=None):
        return Campaign.objects.create(owner=owner,slug=slug,title=slug,description="Cause",goal=100,currency="CDF",campaign_type=self.category,organization=organization)

    def test_personal_campaigns_exclude_other_and_org(self):
        self.campaign(self.user,"mine")
        self.campaign(self.other,"other")
        org=Organization.objects.create(name="Org",created_by=self.user)
        self.campaign(self.user,"org",org)
        r=self.client.get(self.base+"campaigns/").json()
        self.assertEqual([x["slug"] for x in r["results"]],["mine"])

    def test_contributions_exclude_guest_and_other(self):
        c=self.campaign(self.other,"cause")
        for user in (self.user,self.other,None):
            contributor=Contributor.objects.create(campaign=c,user=user)
            Payment.objects.create(contributor=contributor,amount=50,currency="CDF")
        r=self.client.get(self.base+"contributions/").json()
        self.assertEqual(r["count"],1)
        self.assertEqual(r["results"][0]["status"],"pending")
        self.assertNotIn("provider_reference",r["results"][0])

    def test_anonymous_denied(self):
        self.client.logout()
        for endpoint in ("campaigns/","contributions/","avatar/"):
            self.assertEqual(self.client.get(self.base+endpoint).status_code,401)

    def test_history_pagination(self):
        for i in range(21):
            self.campaign(self.user,f"cause-{i}")
        self.assertEqual(len(self.client.get(self.base+"campaigns/").json()["results"]),20)
        self.assertEqual(len(self.client.get(self.base+"campaigns/?page=2").json()["results"]),1)
