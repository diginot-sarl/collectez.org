import json
from django.core.cache import cache
from django.test import Client, TestCase
from django.utils import timezone
from .models import User, Campaign, CampaignType, CampaignAudit, Contributor, Payment, Organization, OrganizationMembership

class ReportingTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user=User.objects.create_user("owner@example.org","test-password-2026",email_verified_at=timezone.now())
        self.other=User.objects.create_user("other@example.org","test-password-2026",email_verified_at=timezone.now())
        self.category=CampaignType.objects.create(name="Santé",slug="health")
        self.client=Client(enforce_csrf_checks=True)
        self.login(self.user)
        self.data={"title":"Cause","description":"Description","category":"health","goal":"100.00","currency":"USD","reception_phone":"+243810000000"}
        self.base="/api/v1/manage/campaigns/"
        r=self.post(self.base,self.data)
        self.assertEqual(r.status_code,201,r.content)
        self.c=Campaign.objects.get(pk=r.json()["id"])
        self.path=self.base+str(self.c.pk)+"/"

    def login(self,user):
        self.client.force_login(user)
        self.token=self.client.get("/api/v1/auth/session/").json()["csrf_token"]

    def post(self,path,data):
        return self.client.post(path,json.dumps(data),content_type="application/json",HTTP_X_CSRFTOKEN=self.token)

    def test_editorial_does_not_change_financial_fields_or_slug(self):
        self.assertEqual(self.post(self.path+"publish/",{}).status_code,200)
        self.assertEqual(self.post(self.path+"editorial/",{"title":"Nouveau","description":"Texte","goal":"9","currency":"CDF","reception_phone":"+243820000000"}).status_code,200)
        old_slug=self.c.slug
        self.c.refresh_from_db()
        self.assertEqual(self.c.title,"Nouveau")
        self.assertEqual(str(self.c.goal),"100.00")
        self.assertEqual(self.c.currency,"USD")
        self.assertEqual(self.c.reception_phone,"+243810000000")
        self.assertEqual(self.c.slug,old_slug)

    def test_editorial_only_published(self):
        payload={"title":"Nouveau","description":"Texte"}
        self.assertEqual(self.post(self.path+"editorial/",payload).status_code,409)
        self.post(self.path+"publish/",{})
        self.post(self.path+"close/",{})
        self.assertEqual(self.post(self.path+"editorial/",payload).status_code,409)

    def test_audit_records_field_names_not_private_values(self):
        self.post(self.path,{**self.data,"reception_phone":"+243820000000"})
        self.post(self.path+"publish/",{})
        self.post(self.path+"editorial/",{"title":"Nouveau","description":"Texte"})
        self.post(self.path+"close/",{})
        r=self.client.get(self.path+"audit/")
        self.assertEqual(r.status_code,200)
        self.assertEqual([x["action"] for x in r.json()["results"]],["closed","editorial_updated","published","draft_updated","created"])
        self.assertNotIn("+243",r.content.decode())
        self.assertEqual(r.json()["results"][3]["changed_fields"],["reception_phone"])

    def test_statistics_separate_status_and_currency(self):
        contributor=Contributor.objects.create(campaign=self.c)
        for amount,currency,status in [(10,"USD","confirmed"),(15,"USD","confirmed"),(40,"USD","pending"),(3,"USD","failed"),(2,"USD","refunded"),(99,"CDF","confirmed")]:
            Payment.objects.create(contributor=contributor,amount=amount,currency=currency,status=status)
        rows=self.client.get(self.path+"statistics/").json()["currencies"]
        self.assertEqual(rows[0]["statuses"]["confirmed"],{"amount":"25.00","count":2})
        self.assertEqual(rows[0]["statuses"]["pending"]["amount"],"40.00")
        self.assertEqual(rows[0]["contributor_count"],1)
        self.assertEqual(rows[1]["statuses"]["confirmed"]["amount"],"0.00")

    def test_private_endpoints_and_csrf(self):
        self.assertEqual(self.client.post(self.path+"editorial/",{},content_type="application/json").status_code,403)
        self.login(self.other)
        for url in ("audit/","statistics/"):
            self.assertEqual(self.client.get(self.path+url).status_code,404)
        self.assertEqual(self.post(self.path+"editorial/",{"title":"X","description":"Y"}).status_code,404)

    def test_organization_report_isolated(self):
        org=Organization.objects.create(name="Org",created_by=self.user)
        OrganizationMembership.objects.create(organization=org,user=self.user,role="owner")
        c=Campaign.objects.create(owner=self.user,organization=org,campaign_type=self.category,title="Org cause",slug="org-cause",description="Cause",goal=100,currency="CDF")
        Payment.objects.create(contributor=Contributor.objects.create(campaign=c),amount=500,currency="CDF",status="confirmed")
        Payment.objects.create(contributor=Contributor.objects.create(campaign=self.c),amount=100,currency="USD",status="confirmed")
        url=f"/api/v1/account/organizations/{org.pk}/statistics/"
        rows=self.client.get(url).json()["currencies"]
        self.assertEqual(rows[0]["statuses"]["confirmed"]["amount"],"0.00")
        self.assertEqual(rows[1]["statuses"]["confirmed"]["amount"],"500.00")
        self.login(self.other)
        self.assertEqual(self.client.get(url).status_code,404)

    def test_no_audit_for_failed_or_unchanged_edit(self):
        self.post(self.path+"publish/",{})
        n=CampaignAudit.objects.filter(campaign=self.c).count()
        self.post(self.path+"editorial/",{"title":self.data["title"],"description":self.data["description"]})
        self.assertEqual(CampaignAudit.objects.filter(campaign=self.c).count(),n)
        self.post(self.path+"editorial/",{"title":"","description":""})
        self.assertEqual(CampaignAudit.objects.filter(campaign=self.c).count(),n)
