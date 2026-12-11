import json
from datetime import timedelta
from urllib.parse import urlsplit, parse_qs
from unittest.mock import patch
from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase
from django.utils import timezone
from .models import User, Organization, OrganizationMembership as Membership, OrganizationInvitation as Invitation

class InvitationTests(TestCase):
    def setUp(self):
        cache.clear()
        def user(email):
            return User.objects.create_user(email,"Strong-pass-2026!",email_verified_at=timezone.now())
        self.owner=user("owner@example.org")
        self.recipient=user("member@example.org")
        self.other=user("other@example.org")
        self.org=Organization.objects.create(name="Solidarité",handle="solidarite",created_by=self.owner)
        Membership.objects.create(organization=self.org,user=self.owner,role="owner")
        self.client=Client(enforce_csrf_checks=True)
        self.base=f"/api/v1/account/organizations/{self.org.pk}/"
        self.accept_url="/api/v1/account/invitations/accept/"
        self.login(self.owner)

    def login(self,user):
        self.client.force_login(user)
        self.csrf=self.client.get("/api/v1/auth/session/").json()["csrf_token"]

    def post(self,path,data):
        return self.client.post(path,json.dumps(data),content_type="application/json",HTTP_X_CSRFTOKEN=self.csrf)

    def invite(self,role="editor",email="MEMBER@example.org"):
        r=self.post(self.base+"invitations/",{"email":email,"role":role})
        self.assertEqual(r.status_code,201,r.content)
        self.assertTrue(r.json()["email_sent"])
        url=next(line for line in mail.outbox[-1].body.splitlines() if line.startswith("http"))
        token=parse_qs(urlsplit(url).fragment)["token"][0]
        self.assertNotIn(token,r.content.decode())
        self.assertNotEqual(Invitation.objects.get(pk=r.json()["id"]).token_hash,token)
        return r.json()["id"],token

    def test_accept_once(self):
        pk,token=self.invite()
        self.login(self.recipient)
        self.assertEqual(self.post(self.accept_url,{"token":token}).status_code,200)
        self.assertEqual(Membership.objects.get(organization=self.org,user=self.recipient).role,"editor")
        self.assertIsNotNone(Invitation.objects.get(pk=pk).accepted_at)
        self.assertEqual(self.post(self.accept_url,{"token":token}).status_code,400)

    def test_wrong_or_unverified_account(self):
        _,token=self.invite()
        self.login(self.other)
        self.assertEqual(self.post(self.accept_url,{"token":token}).status_code,400)
        self.recipient.email_verified_at=None
        self.recipient.save(update_fields=["email_verified_at"])
        self.login(self.recipient)
        self.assertEqual(self.post(self.accept_url,{"token":token}).status_code,403)
        self.assertFalse(Membership.objects.filter(organization=self.org,user=self.recipient).exists())

    def test_expired(self):
        pk,token=self.invite()
        Invitation.objects.filter(pk=pk).update(expires_at=timezone.now()-timedelta(seconds=1))
        self.login(self.recipient)
        self.assertEqual(self.post(self.accept_url,{"token":token}).status_code,400)

    def test_revocation(self):
        pk,token=self.invite()
        self.assertEqual(self.client.delete(self.base+f"invitations/{pk}/",HTTP_X_CSRFTOKEN=self.csrf).status_code,200)
        self.login(self.recipient)
        self.assertEqual(self.post(self.accept_url,{"token":token}).status_code,400)

    def test_renewal(self):
        pk,old=self.invite()
        self.assertEqual(self.post(self.base+"invitations/",{"email":self.recipient.email,"role":"editor"}).status_code,429)
        Invitation.objects.filter(pk=pk).update(created_at=timezone.now()-timedelta(minutes=2))
        _,new=self.invite()
        self.assertNotEqual(old,new)
        self.login(self.recipient)
        self.assertEqual(self.post(self.accept_url,{"token":old}).status_code,400)
        self.assertEqual(self.post(self.accept_url,{"token":new}).status_code,200)

    def test_admin_and_viewer(self):
        member=Membership.objects.create(organization=self.org,user=self.other,role="admin")
        pk,_=self.invite("admin")
        self.login(self.other)
        self.assertEqual(self.post(self.base+"invitations/",{"email":"new@example.org","role":"admin"}).status_code,403)
        self.assertEqual(self.client.delete(self.base+f"invitations/{pk}/",HTTP_X_CSRFTOKEN=self.csrf).status_code,403)
        self.assertEqual(self.client.get(self.base+"invitations/").json()["count"],0)
        self.invite("viewer","new@example.org")
        member.role="viewer"
        member.save(update_fields=["role"])
        self.assertEqual(self.client.get(self.base+"invitations/").status_code,403)

    def test_demotion_revokes(self):
        member=Membership.objects.create(organization=self.org,user=self.other,role="admin")
        self.login(self.other)
        pk,token=self.invite()
        self.login(self.owner)
        self.assertEqual(self.post(self.base+f"members/{member.pk}/",{"role":"viewer"}).status_code,200)
        self.assertIsNotNone(Invitation.objects.get(pk=pk).revoked_at)
        self.login(self.recipient)
        self.assertEqual(self.post(self.accept_url,{"token":token}).status_code,400)

    def test_existing_member_not_promoted(self):
        _,token=self.invite("admin")
        Membership.objects.create(organization=self.org,user=self.recipient,role="viewer")
        self.assertEqual(self.post(self.base+"invitations/",{"email":self.recipient.email,"role":"admin"}).status_code,409)
        self.login(self.recipient)
        self.assertEqual(self.post(self.accept_url,{"token":token}).status_code,409)
        self.assertEqual(Membership.objects.get(organization=self.org,user=self.recipient).role,"viewer")

    def test_smtp_failure(self):
        with patch("core.invitation_views.send_organization_invitation",return_value=False):
            r=self.post(self.base+"invitations/",{"email":self.recipient.email,"role":"viewer"})
        self.assertEqual(r.status_code,201)
        self.assertFalse(r.json()["email_sent"])
        self.assertEqual(self.client.get(self.base+"invitations/").json()["results"][0]["status"],"pending")

    def test_csrf_and_isolation(self):
        self.assertEqual(self.client.post(self.base+"invitations/",{},content_type="application/json").status_code,403)
        self.assertEqual(self.client.post(self.accept_url,{},content_type="application/json").status_code,403)
        pk,_=self.invite()
        second=Organization.objects.create(name="Second",created_by=self.owner)
        Membership.objects.create(organization=second,user=self.owner,role="owner")
        self.assertEqual(self.client.delete(f"/api/v1/account/organizations/{second.pk}/invitations/{pk}/",HTTP_X_CSRFTOKEN=self.csrf).status_code,404)
        self.login(self.other)
        self.assertEqual(self.client.get(self.base+"invitations/").status_code,404)
