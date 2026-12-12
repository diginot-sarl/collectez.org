from io import BytesIO
from tempfile import TemporaryDirectory
from django.test import TestCase,Client,override_settings
from django.utils import timezone
from django.core.files.storage import default_storage
from django.core.cache import cache
from .models import User,CampaignType,Campaign,CampaignAudit,CampaignMedia,Contributor
from .test_media import upload
from .services import publish_campaign

class DraftFinalizationTests(TestCase):
    def setUp(self):
        cache.clear()
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        setting=override_settings(MEDIA_ROOT=temp.name)
        setting.enable()
        self.addCleanup(setting.disable)
        self.owner=User.objects.create_user("owner@example.org","Strong-pass-2026!",email_verified_at=timezone.now())
        self.other=User.objects.create_user("other@example.org","Strong-pass-2026!",email_verified_at=timezone.now())
        category=CampaignType.objects.create(name="Santé",slug="health")
        self.c=Campaign.objects.create(owner=self.owner,campaign_type=category,title="Cause",slug="cause",description="Test",goal=100,currency="USD",reception_phone="+243810000000")
        self.client=Client(enforce_csrf_checks=True)
        self.base=f"/api/v1/manage/campaigns/{self.c.pk}/"
        self.login(self.owner)

    def login(self,user):
        self.client.force_login(user)
        self.token=self.client.get("/api/v1/auth/session/").json()["csrf_token"]

    def post(self,path,data=None):
        return self.client.post(self.base+path,data or {},HTTP_X_CSRFTOKEN=self.token)

    def photo(self):
        r=self.post("media/",{"image":upload((400,300)),"caption":"Photo"})
        self.assertEqual(r.status_code,201,r.content)
        return CampaignMedia.objects.get(pk=r.json()["id"])

    def test_replace_preserves_position_and_removes_old_object(self):
        old=self.photo()
        old_url=f"/api/v1/media/{old.pk}/{old.variants[0]['width']}/"
        with self.captureOnCommitCallbacks(execute=True):
            r=self.post(f"media/{old.pk}/",{"image":upload((600,300)),"caption":"Nouvelle"})
        self.assertEqual(r.status_code,200,r.content)
        new=CampaignMedia.objects.get(pk=r.json()["id"])
        self.assertEqual(new.position,old.position)
        self.assertNotEqual(new.pk,old.pk)
        self.assertFalse(default_storage.exists(old.variants[0]["key"]))
        self.assertEqual(self.client.get(old_url).status_code,404)
        self.assertTrue(CampaignAudit.objects.filter(campaign=self.c,action="photo_replaced").exists())

    def test_invalid_replacement_preserves_original(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        old=self.photo()
        self.assertEqual(self.post(f"media/{old.pk}/",{"image":SimpleUploadedFile("bad.png",b"bad")}).status_code,400)
        self.assertTrue(CampaignMedia.objects.filter(pk=old.pk).exists())
        self.assertTrue(default_storage.exists(old.variants[0]["key"]))

    def test_discard_preserves_audit_and_hides_draft(self):
        old=self.photo()
        with self.captureOnCommitCallbacks(execute=True):
            r=self.post("discard/")
        self.assertEqual(r.status_code,200,r.content)
        self.c.refresh_from_db()
        self.assertEqual(self.c.status,"discarded")
        self.assertEqual(self.c.reception_phone,"")
        self.assertFalse(default_storage.exists(old.variants[0]["key"]))
        self.assertEqual(self.client.get(self.base).status_code,404)
        self.assertEqual(self.client.get("/api/v1/account/campaigns/").json()["count"],0)
        self.assertEqual(self.post("publish/").status_code,404)
        self.assertTrue(CampaignAudit.objects.filter(campaign=self.c,action="draft_discarded").exists())

    def test_discard_rejects_activity_and_publication(self):
        Contributor.objects.create(campaign=self.c)
        self.assertEqual(self.post("discard/").status_code,409)
        publish_campaign(self.c.pk,self.owner)
        self.assertEqual(self.post("discard/").status_code,409)

    def test_access_and_csrf(self):
        old=self.photo()
        self.assertEqual(self.client.post(self.base+"discard/",{}).status_code,403)
        self.login(self.other)
        self.assertEqual(self.post("discard/").status_code,404)
        self.assertEqual(self.post(f"media/{old.pk}/",{"image":upload((50,50))}).status_code,404)
