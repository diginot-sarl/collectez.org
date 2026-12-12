import json
from django.core.cache import cache
from django.test import Client, TestCase
from django.utils import timezone
from .models import User, Campaign, CampaignType, CampaignMedia, Organization, OrganizationMembership

class CampaignManageTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user=User.objects.create_user("owner@example.org","Strong-pass-2026!",email_verified_at=timezone.now())
        self.other=User.objects.create_user("other@example.org","Strong-pass-2026!",email_verified_at=timezone.now())
        self.category=CampaignType.objects.create(name="Santé",slug="health")
        self.client=Client(enforce_csrf_checks=True)
        self.base="/api/v1/manage/campaigns/"
        self.data={"title":"Une cause","description":"Description","category":"health","goal":"100.50","currency":"USD","reception_phone":"+243810000000"}
        self.login(self.user)

    def login(self,user):
        self.client.force_login(user)
        self.csrf=self.client.get("/api/v1/auth/session/").json()["csrf_token"]

    def post(self,url,data):
        return self.client.post(url,json.dumps(data),content_type="application/json",HTTP_X_CSRFTOKEN=self.csrf)

    def create(self,**extra):
        r=self.post(self.base,{**self.data,**extra})
        self.assertEqual(r.status_code,201,r.content)
        return Campaign.objects.get(pk=r.json()["id"])

    def test_create_draft_unique_slug_and_private(self):
        a=self.create()
        b=self.create()
        self.assertNotEqual(a.slug,b.slug)
        self.assertEqual(a.status,"draft")
        self.assertEqual(self.client.get("/api/v1/campaigns/").json()["count"],0)

    def test_publish_close_and_no_private_phone(self):
        c=self.create()
        p=self.base+f"{c.pk}/"
        self.assertEqual(self.post(p+"publish/",{}).status_code,200)
        public=self.client.get("/api/v1/campaigns/"+c.slug+"/").json()
        self.assertNotIn("reception_phone",public)
        self.assertEqual(self.post(p,self.data).status_code,409)
        self.assertEqual(self.post(p+"close/",{}).status_code,200)
        self.assertEqual(self.client.get("/api/v1/campaigns/"+c.slug+"/").status_code,404)

    def test_phone_required_at_publication(self):
        c=self.create(reception_phone="")
        p=self.base+f"{c.pk}/"
        self.assertEqual(self.post(p+"publish/",{}).status_code,400)
        self.assertEqual(self.post(p,self.data).status_code,200)
        self.assertEqual(self.post(p+"publish/",{}).status_code,200)

    def test_invalid_currency_goal_category(self):
        for values in ({"currency":"EUR"},{"goal":"0"},{"category":"missing"},{"reception_phone":"+33123456789"}):
            self.assertEqual(self.post(self.base,{**self.data,**values}).status_code,400)
        self.category.active=False
        self.category.save()
        self.assertEqual(self.post(self.base,self.data).status_code,400)

    def test_unverified_and_csrf(self):
        self.assertEqual(self.client.post(self.base,json.dumps(self.data),content_type="application/json").status_code,403)
        self.user.email_verified_at=None
        self.user.save(update_fields=["email_verified_at"])
        self.assertEqual(self.post(self.base,self.data).status_code,403)

    def test_personal_isolation(self):
        c=self.create()
        self.login(self.other)
        p=self.base+f"{c.pk}/"
        self.assertEqual(self.client.get(p).status_code,404)
        self.assertEqual(self.post(p+"publish/",{}).status_code,404)

    def test_organization_permissions_and_register(self):
        org=Organization.objects.create(name="Org",created_by=self.user)
        OrganizationMembership.objects.create(organization=org,user=self.user,role="owner")
        member=OrganizationMembership.objects.create(organization=org,user=self.other,role="viewer")
        c=self.create(organization_id=org.pk)
        self.login(self.other)
        self.assertEqual(self.post(self.base,{**self.data,"organization_id":org.pk}).status_code,404)
        rows=self.client.get(f"/api/v1/account/organizations/{org.pk}/campaigns/").json()["results"]
        self.assertEqual(rows[0]["id"],c.pk)
        self.assertFalse(rows[0]["can_edit"])
        member.role="editor"
        member.save()
        self.assertEqual(self.post(self.base,{**self.data,"organization_id":org.pk}).status_code,201)

    def test_reorder_gallery_and_duplicate_rejected(self):
        c=self.create()
        a=CampaignMedia.objects.create(campaign=c,position=0)
        b=CampaignMedia.objects.create(campaign=c,position=1)
        p=self.base+f"{c.pk}/media/order/"
        self.assertEqual(self.post(p,{"ids":[str(a.pk),str(a.pk)]}).status_code,400)
        r=self.post(p,{"ids":[str(b.pk),str(a.pk)]})
        self.assertEqual(r.status_code,200,r.content)
        self.assertEqual(list(c.media.values_list("pk",flat=True)),[b.pk,a.pk])

    def test_status_and_owner_not_mass_assignable(self):
        c=self.create(status="published",owner=self.other.pk)
        self.assertEqual(c.status,"draft")
        self.assertEqual(c.owner,self.user)

    def test_long_description_with_unicode(self):
        description=("Élan de solidarité. " * 600).strip()
        c=self.create(description=description)
        self.assertEqual(c.description,description)
