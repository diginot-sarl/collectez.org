from io import BytesIO
from tempfile import TemporaryDirectory
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.files.storage import default_storage
from django.test import Client, TestCase, override_settings
from django.utils import timezone
from PIL import Image
from .models import User,Campaign,CampaignType,CampaignUpdate,CampaignAudit,Organization,OrganizationMembership

class UpdateTests(TestCase):
    def setUp(self):
        cache.clear()
        self.temp=TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        settings=override_settings(MEDIA_ROOT=self.temp.name)
        settings.enable()
        self.addCleanup(settings.disable)
        self.owner=User.objects.create_user("owner@example.org","Strong-pass-2026!",email_verified_at=timezone.now())
        self.other=User.objects.create_user("other@example.org","Strong-pass-2026!",email_verified_at=timezone.now())
        cat=CampaignType.objects.create(name="Santé",slug="health")
        self.c=Campaign.objects.create(owner=self.owner,campaign_type=cat,title="Cause",slug="cause",description="Test",goal=100,currency="USD",status="published",published_at=timezone.now(),reception_phone="+243810000000")
        self.client=Client(enforce_csrf_checks=True)
        self.public="/api/v1/campaigns/cause/updates/"
        self.base=f"/api/v1/manage/campaigns/{self.c.pk}/updates/"
        self.login(self.owner)

    def login(self,user):
        self.client.force_login(user)
        self.csrf=self.client.get("/api/v1/auth/session/").json()["csrf_token"]

    def image(self):
        buf=BytesIO()
        Image.new("RGB",(800,600),"green").save(buf,"PNG")
        return SimpleUploadedFile("photo.png",buf.getvalue(),content_type="image/png")

    def post(self,path=None,**fields):
        return self.client.post(path or self.base,{"title":"Avancement","text":"Merci à tous",**fields},HTTP_X_CSRFTOKEN=self.csrf)

    def test_publish_public_and_audit(self):
        r=self.post(video_url="https://youtu.be/abc")
        self.assertEqual(r.status_code,201,r.content)
        item=Client().get(self.public).json()["results"][0]
        self.assertEqual(item["title"],"Avancement")
        self.assertNotIn("author",item)
        self.assertEqual(item["video_url"],"https://youtu.be/abc")
        self.assertTrue(CampaignAudit.objects.filter(campaign=self.c,action="update_published").exists())

    def test_image_webp_and_versioned_replacement(self):
        r=self.post(image=self.image())
        self.assertEqual(r.status_code,201,r.content)
        row=CampaignUpdate.objects.get()
        old=list(row.variants)
        url=r.json()["variants"][0]["url"]+"/"
        response=Client().get(url)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response["Content-Type"],"image/webp")
        self.assertEqual(Image.open(BytesIO(b"".join(response.streaming_content))).format,"WEBP")
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.post(self.base+str(row.pk)+"/",image=self.image()).status_code,200)
        self.assertEqual(Client().get(url).status_code,404)
        self.assertFalse(default_storage.exists(old[0]["key"]))

    def test_hide_and_cleanup(self):
        r=self.post(image=self.image())
        row=CampaignUpdate.objects.get()
        key=row.variants[0]["key"]
        url=r.json()["variants"][0]["url"]+"/"
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.client.delete(self.base+str(row.pk)+"/",HTTP_X_CSRFTOKEN=self.csrf).status_code,200)
        self.assertEqual(Client().get(self.public).json()["count"],0)
        self.assertEqual(Client().get(url).status_code,404)
        self.assertFalse(default_storage.exists(key))
        self.assertEqual(self.post(self.base+str(row.pk)+"/").status_code,404)

    def test_video_allowlist_and_invalid_image(self):
        for video in ("http://youtu.be/abc","https://youtube.com.evil.example/a","https://user@youtube.com/a"):
            self.assertEqual(self.post(video_url=video).status_code,400)
        self.assertEqual(self.post(image=SimpleUploadedFile("fake.png",b"bad")).status_code,400)
        self.assertEqual(CampaignUpdate.objects.count(),0)

    def test_permissions_csrf_and_unverified(self):
        self.assertEqual(self.client.post(self.base,{"title":"Test","text":"Test"}).status_code,403)
        self.login(self.other)
        self.assertEqual(self.post().status_code,404)
        self.assertEqual(self.client.get(self.base).status_code,404)
        self.owner.email_verified_at=None
        self.owner.save(update_fields=["email_verified_at"])
        self.login(self.owner)
        self.assertEqual(self.post().status_code,403)

    def test_closed_campaign_and_photo_private(self):
        r=self.post(image=self.image())
        url=r.json()["variants"][0]["url"]+"/"
        self.c.status="closed"
        self.c.save(update_fields=["status"])
        self.assertEqual(Client().get(self.public).status_code,404)
        self.assertEqual(Client().get(url).status_code,404)
        response=self.client.get(url)
        self.assertEqual(response["Cache-Control"],"private, no-store")
        b"".join(response.streaming_content)
        self.assertEqual(self.post().status_code,409)

    def test_organization_revoked_creator_no_access(self):
        org=Organization.objects.create(name="Org",created_by=self.other)
        OrganizationMembership.objects.create(organization=org,user=self.other,role="owner")
        self.c.organization=org
        self.c.save(update_fields=["organization"])
        self.assertEqual(self.post().status_code,404)
        self.login(self.other)
        self.assertEqual(self.post().status_code,201)
