from io import BytesIO
import json
from tempfile import TemporaryDirectory
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.utils import timezone
from PIL import Image
from .models import User, Organization, OrganizationMembership as Membership, Campaign, CampaignType

class OrganizationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        setting=override_settings(MEDIA_ROOT=self.tmp.name)
        setting.enable()
        self.addCleanup(setting.disable)
        self.owner=User.objects.create_user("owner@example.org","test-password-2026",email_verified_at=timezone.now())
        self.other=User.objects.create_user("other@example.org","test-password-2026",email_verified_at=timezone.now())
        self.client=Client(enforce_csrf_checks=True)
        self.base="/api/v1/account/organizations/"
        self.login(self.owner)
        self.data={"name":"Solidarité","handle":"solidarite","description":"Une cause"}

    def login(self,user):
        self.client.force_login(user)
        self.token=self.client.get("/api/v1/auth/session/").json()["csrf_token"]

    def post(self,url,data):
        return self.client.post(url,json.dumps(data),content_type="application/json",HTTP_X_CSRFTOKEN=self.token)

    def create(self):
        r=self.post(self.base,self.data)
        self.assertEqual(r.status_code,201,r.content)
        return Organization.objects.get(pk=r.json()["id"])

    def test_create_owner_and_unique_handle(self):
        org=self.create()
        self.assertEqual(Membership.objects.get(organization=org,user=self.owner).role,"owner")
        self.assertEqual(self.post(self.base,self.data).status_code,409)
        self.assertEqual(Organization.objects.count(),1)

    def test_invalid_handle_and_unverified(self):
        self.assertEqual(self.post(self.base,{**self.data,"handle":"admin"}).status_code,400)
        self.assertEqual(self.post(self.base,{**self.data,"handle":"UPPER"}).status_code,400)
        self.owner.email_verified_at=None
        self.owner.save(update_fields=["email_verified_at"])
        self.assertEqual(self.post(self.base,self.data).status_code,403)

    def test_membership_isolation(self):
        org=self.create()
        self.login(self.other)
        self.assertEqual(self.client.get(self.base).json()["count"],0)
        self.assertEqual(self.client.get(self.base+str(org.pk)+"/").status_code,404)
        self.assertEqual(self.client.get(self.base+str(org.pk)+"/members/").status_code,404)

    def test_viewer_cannot_edit_or_read_other_emails(self):
        org=self.create()
        Membership.objects.create(organization=org,user=self.other,role="viewer")
        self.login(self.other)
        path=self.base+str(org.pk)+"/"
        self.assertEqual(self.post(path,{"name":"Changed","description":""}).status_code,403)
        rows=self.client.get(path+"members/").json()["results"]
        self.assertTrue(all("email" not in row for row in rows if not row["is_self"]))

    def test_role_change_and_revocation(self):
        org=self.create()
        member=Membership.objects.create(organization=org,user=self.other,role="viewer")
        path=self.base+str(org.pk)+"/members/"+str(member.pk)+"/"
        self.assertEqual(self.post(path,{"role":"editor"}).status_code,200)
        self.assertEqual(self.post(path,{"role":"owner"}).status_code,400)
        self.assertEqual(self.client.delete(path,HTTP_X_CSRFTOKEN=self.token).status_code,200)
        self.login(self.other)
        self.assertEqual(self.client.get(self.base+str(org.pk)+"/").status_code,404)

    def test_admin_cannot_remove_owner_or_promote_admin(self):
        org=self.create()
        admin=Membership.objects.create(organization=org,user=self.other,role="admin")
        third=User.objects.create_user("third@example.org","test-password-2026")
        viewer=Membership.objects.create(organization=org,user=third,role="viewer")
        owner=Membership.objects.get(organization=org,user=self.owner)
        self.login(self.other)
        path=self.base+str(org.pk)+"/members/"
        self.assertEqual(self.client.delete(path+str(owner.pk)+"/",HTTP_X_CSRFTOKEN=self.token).status_code,403)
        self.assertEqual(self.post(path+str(viewer.pk)+"/",{"role":"admin"}).status_code,403)
        self.assertEqual(self.post(path+str(viewer.pk)+"/",{"role":"editor"}).status_code,200)

    def test_public_profile_and_catalog_hide_private_fields(self):
        org=self.create()
        category=CampaignType.objects.create(name="Santé",slug="sante")
        Campaign.objects.create(owner=self.owner,organization=org,campaign_type=category,title="Draft",slug="draft",description="Private",goal=100,currency="CDF")
        self.client.logout()
        data=self.client.get("/api/v1/public/organizations/solidarite/").json()
        self.assertEqual(set(data),{"name","handle","description","logo_url"})
        self.assertEqual(self.client.get("/api/v1/campaigns/?organization=solidarite").json()["count"],0)

    def test_logo_webp_and_csrf(self):
        org=self.create()
        buf=BytesIO()
        Image.new("RGBA",(900,600),(0,100,0,120)).save(buf,"PNG")
        def file():
            return SimpleUploadedFile("logo.png",buf.getvalue(),content_type="image/png")
        path=self.base+str(org.pk)+"/logo/"
        self.assertEqual(self.client.post(path,{"image":file()}).status_code,403)
        r=self.client.post(path,{"image":file()},HTTP_X_CSRFTOKEN=self.token)
        self.assertEqual(r.status_code,200,r.content)
        self.client.logout()
        r=self.client.get("/api/v1/public/organizations/solidarite/logo/")
        self.assertEqual(r["Content-Type"],"image/webp")
        with Image.open(BytesIO(b"".join(r.streaming_content))) as image:
            self.assertLessEqual(max(image.size),512)
            self.assertEqual(image.format,"WEBP")

    def test_anonymous_management_denied(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.base).status_code,401)
