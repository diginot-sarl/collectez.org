import json
from django.contrib.auth.models import Permission
from django.core.cache import cache
from django.test import Client, TestCase
from django.utils import timezone
from .models import User, Organization, OrganizationMembership, CampaignType, Campaign, Contributor, Payment, PaymentIntent, PlatformAudit
import uuid

class BackofficeTests(TestCase):
    def setUp(self):
        cache.clear()
        self.admin=User.objects.create_superuser("admin@example.org","Strong-pass-2026!")
        self.staff=User.objects.create_user("staff@example.org","Strong-pass-2026!",is_staff=True)
        self.user=User.objects.create_user("donor@example.org","Strong-pass-2026!",first_name="Donateur",email_verified_at=timezone.now())
        self.org=Organization.objects.create(name="Solidarité",handle="solidarite",created_by=self.user)
        OrganizationMembership.objects.create(organization=self.org,user=self.user,role="owner")
        category=CampaignType.objects.create(name="Santé",slug="health")
        self.c=Campaign.objects.create(owner=self.user,organization=self.org,campaign_type=category,title="Cause",slug="cause",description="Test",goal=100,currency="USD",status="published",published_at=timezone.now(),reception_phone="+243810000000")
        self.client=Client(enforce_csrf_checks=True)
        self.base="/api/v1/backoffice/"

    def login(self,user):
        self.client.force_login(user)
        self.token=self.client.get("/api/v1/auth/session/").json()["csrf_token"]

    def grant(self,*names):
        self.staff.user_permissions.add(*Permission.objects.filter(content_type__app_label="core",codename__in=names))

    def post(self,pk,active,reason="Motif de test"):
        return self.client.post(self.base+f"users/{pk}/status/",json.dumps({"active":active,"reason":reason}),content_type="application/json",HTTP_X_CSRFTOKEN=self.token)

    def test_anonymous_ordinary_and_staff_without_permission_denied(self):
        self.assertEqual(self.client.get(self.base+"session/").status_code,401)
        for u in (self.user,self.staff):
            self.login(u)
            self.assertEqual(self.client.get(self.base+"dashboard/").status_code,403)
            self.assertEqual(self.client.get(self.base+"users/").status_code,403)

    def test_permissions_scope_dashboard_and_lists(self):
        self.grant("view_organization")
        self.login(self.staff)
        self.assertEqual(self.client.get(self.base+"session/").json()["sections"],["organizations"])
        self.assertEqual(set(self.client.get(self.base+"dashboard/").json()),{"organizations"})
        self.assertEqual(self.client.get(self.base+"users/").status_code,403)
        row=self.client.get(self.base+"organizations/?q=solidarite").json()["results"][0]
        self.assertEqual(row["member_count"],1)
        self.assertEqual(row["campaign_count"],1)

    def test_superuser_search_and_privacy(self):
        self.login(self.admin)
        row=self.client.get(self.base+"users/?q=donateur").json()["results"][0]
        self.assertEqual(row["id"],self.user.pk)
        self.assertNotIn("password",row)
        self.assertNotIn("phone",row)
        self.assertNotIn("session_version",row)
        self.assertTrue(row["can_change_status"])

    def test_staff_read_only_and_no_privilege_escalation(self):
        self.grant("view_user")
        self.login(self.staff)
        self.assertFalse(self.client.get(self.base+"users/?q=donor").json()["results"][0]["can_change_status"])
        self.assertEqual(self.post(self.user.pk,False).status_code,403)
        self.assertEqual(PlatformAudit.objects.count(),0)

    def test_suspension_revokes_old_sessions_even_after_reactivation(self):
        donor=Client()
        donor.force_login(self.user)
        self.assertIsNotNone(donor.get("/api/v1/auth/session/").json()["user"])
        self.login(self.admin)
        self.assertEqual(self.post(self.user.pk,False).status_code,200)
        self.assertEqual(self.post(self.user.pk,True).status_code,200)
        self.assertIsNone(donor.get("/api/v1/auth/session/").json()["user"])
        self.assertTrue(donor.login(email=self.user.email,password="Strong-pass-2026!"))
        self.assertEqual(list(PlatformAudit.objects.values_list("action",flat=True)),["user_reactivated","user_suspended"])

    def test_protected_staff_self_and_missing_reason(self):
        self.login(self.admin)
        for target in (self.admin,self.staff):
            self.assertEqual(self.post(target.pk,False).status_code,403)
        self.assertEqual(self.post(self.user.pk,False,"").status_code,400)
        self.assertEqual(PlatformAudit.objects.count(),0)

    def test_csrf_and_idempotent_status(self):
        self.login(self.admin)
        url=self.base+f"users/{self.user.pk}/status/"
        self.assertEqual(self.client.post(url,{},content_type="application/json").status_code,403)
        self.assertEqual(self.post(self.user.pk,False).status_code,200)
        self.assertEqual(self.post(self.user.pk,False).status_code,200)
        self.assertEqual(PlatformAudit.objects.count(),1)
        self.user.refresh_from_db()
        self.assertEqual(self.user.session_version,1)

    def test_dashboard_excludes_sandbox_and_mismatched_currency(self):
        p=Contributor.objects.create(campaign=self.c)
        Payment.objects.create(contributor=p,amount=25,currency="USD",status="confirmed")
        Payment.objects.create(contributor=p,amount=99,currency="CDF",status="confirmed")
        PaymentIntent.objects.create(campaign=self.c,idempotency_key=uuid.uuid4(),scope="guest:test",amount=100,currency="USD",state="succeeded")
        self.login(self.admin)
        data=self.client.get(self.base+"dashboard/").json()
        self.assertEqual(data["payments"],{"confirmed":1,"currencies":[{"currency":"USD","amount":"25.00"},{"currency":"CDF","amount":"0.00"}]})
        self.assertEqual(data["sandbox"]["confirmed"],1)

    def test_audit_permissions_and_reason(self):
        self.login(self.admin)
        self.post(self.user.pk,False,"Contrôle de test")
        self.assertEqual(self.client.get(self.base+"audit/").json()["results"][0]["reason"],"Contrôle de test")
        self.grant("view_user")
        self.login(self.staff)
        self.assertEqual(self.client.get(self.base+"audit/").status_code,403)

    def test_user_suspended_cannot_authenticate(self):
        self.login(self.admin)
        self.post(self.user.pk,False)
        self.assertFalse(Client().login(email=self.user.email,password="Strong-pass-2026!"))
        self.assertEqual(self.client.get(self.base+"users/?status=suspended").json()["count"],1)
