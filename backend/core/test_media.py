from io import BytesIO
from tempfile import TemporaryDirectory
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image, features
from .models import User, Campaign, CampaignType, CampaignMedia
from .image_processing import optimize_image
from .services import publish_campaign

def upload(size=(1200,800), mode="RGB", fmt="PNG", **options):
    buf = BytesIO()
    Image.new(mode, size, (22,44,66,90) if mode=="RGBA" else (22,44,66)).save(buf, format=fmt, **options)
    return SimpleUploadedFile("test.jpg", buf.getvalue(), content_type="image/jpeg")

class MediaTests(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        setting = override_settings(MEDIA_ROOT=self.tmp.name)
        setting.enable()
        self.addCleanup(setting.disable)
        self.owner = User.objects.create_user("owner@example.com", "test-password-123")
        self.other = User.objects.create_user("other@example.com", "test-password-123")
        category = CampaignType.objects.create(name="Santé",slug="sante")
        self.campaign = Campaign.objects.create(owner=self.owner,campaign_type=category,title="Cause",
            slug="cause", description="Description", goal=100, currency="CDF",reception_phone="+243810000000")
        self.url = f"/api/v1/manage/campaigns/{self.campaign.pk}/media/"

    def test_webp_variants_no_upscale(self):
        self.assertTrue(features.check("webp"))
        result = optimize_image(upload())
        self.assertEqual([v["width"] for v in result], [320,640,1200])
        for v in result:
            with Image.open(BytesIO(v["data"])) as img:
                self.assertEqual(img.format,"WEBP")
                self.assertEqual(img.size,(v["width"],v["height"]))
                self.assertFalse(img.getexif())

    def test_transparency(self):
        result = optimize_image(upload((100,100),"RGBA"))
        with Image.open(BytesIO(result[0]["data"])) as img:
            self.assertEqual(img.mode,"RGBA")
            self.assertEqual(img.getpixel((0,0))[3],90)

    def test_orientation_and_metadata(self):
        exif=Image.Exif()
        exif[274]=6
        exif[270]="private note"
        result=optimize_image(upload((120,60),fmt="JPEG",exif=exif))
        with Image.open(BytesIO(result[0]["data"])) as img:
            self.assertEqual(img.size,(60,120))
            self.assertFalse(img.getexif())

    def test_reject_invalid_bytes(self):
        with self.assertRaises(ValidationError):
            optimize_image(SimpleUploadedFile("bad.png", b"not an image"))

    def test_reject_oversize(self):
        with self.assertRaises(ValidationError):
            optimize_image(SimpleUploadedFile("huge.png", b"x"*(10*1024*1024+1)))

    def test_owner_upload_and_public_visibility(self):
        self.client.force_login(self.owner)
        r=self.client.post(self.url, {"image":upload((400,300)), "caption":"Une photo"})
        self.assertEqual(r.status_code,201,r.content)
        image_url=r.json()["variants"][0]["url"]+"/"
        self.assertNotIn("key",r.json()["variants"][0])
        private_response = self.client.get(image_url)
        self.assertEqual(private_response.status_code,200)
        self.assertEqual(private_response["Cache-Control"],"private, no-store")
        self.assertTrue(b"".join(private_response.streaming_content))
        self.client.logout()
        self.assertEqual(self.client.get(image_url).status_code,404)
        publish_campaign(self.campaign.pk,self.owner)
        response=self.client.get(image_url)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response["Content-Type"],"image/webp")
        with Image.open(BytesIO(b"".join(response.streaming_content))) as img:
            self.assertEqual(img.format,"WEBP")
        self.assertEqual(self.client.get("/api/v1/campaigns/cause/").json()["gallery"][0]["caption"],"Une photo")

    def test_permission_and_delete(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(self.url,{"image":upload((50,50))}).status_code,404)
        self.client.force_login(self.owner)
        r=self.client.post(self.url,{"image":upload((50,50))})
        self.assertEqual(r.status_code,201,r.content)
        item_id=r.json()["id"]
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.client.delete(self.url+item_id+"/").status_code,204)
        self.assertFalse(CampaignMedia.objects.filter(pk=item_id).exists())

    def test_published_upload_blocked_for_now(self):
        publish_campaign(self.campaign.pk,self.owner)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(self.url,{"image":upload((50,50))}).status_code,409)

    def test_extremely_narrow_portrait_has_unique_widths(self):
        result = optimize_image(upload((1,1600)))
        self.assertEqual(len({v["width"] for v in result}),len(result))
        self.assertEqual(result[-1]["height"],1600)
