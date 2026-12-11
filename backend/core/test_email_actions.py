import json
from datetime import timedelta
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, Client
from .models import User
from .transactional_email import verification_token, send_verification

class EmailActionTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(enforce_csrf_checks=True)
        self.base="/api/v1/auth/"
        self.token=self.client.get(self.base+"session/").json()["csrf_token"]
        self.data={"email":"alice@example.org","password":"Strong-pass-2026!","first_name":"Alice","last_name":"Test"}

    def post(self,path,data):
        result=self.client.post(self.base+path+"/",json.dumps(data),content_type="application/json",HTTP_X_CSRFTOKEN=self.token)
        if result.status_code in (200,201):
            self.token=result.json()["csrf_token"]
        return result

    def register(self):
        self.assertEqual(self.post("signup",self.data).status_code,201)
        return User.objects.get(email=self.data["email"])

    def link(self):
        url=next(line for line in mail.outbox[-1].body.splitlines() if line.startswith("http"))
        return {key:values[0] for key,values in parse_qs(urlsplit(url).fragment).items()}

    def test_signup_email_and_verify_once(self):
        self.register()
        self.assertEqual(len(mail.outbox),1)
        self.assertFalse(self.client.get(self.base+"session/").json()["user"]["email_verified"])
        data=self.link()
        self.assertEqual(self.post("verification/confirm",data).status_code,200)
        self.assertTrue(self.client.get(self.base+"session/").json()["user"]["email_verified"])
        self.assertEqual(self.post("verification/confirm",data).status_code,400)

    def test_verify_requires_matching_session(self):
        self.register()
        data=self.link()
        self.post("logout",{})
        self.assertEqual(self.post("verification/confirm",data).status_code,401)
        self.post("signup",{**self.data,"email":"other@example.org"})
        self.assertEqual(self.post("verification/confirm",data).status_code,400)
        self.assertIsNone(User.objects.get(email=self.data["email"]).email_verified_at)

    def test_expired_verification(self):
        user=self.register()
        data=self.link()
        with patch.object(verification_token,"_now",return_value=verification_token._now()+timedelta(hours=25)):
            self.assertEqual(self.post("verification/confirm",data).status_code,400)

    def test_resend_cooldown(self):
        self.register()
        self.assertEqual(self.post("verification/resend",{}).status_code,200)
        self.assertEqual(self.post("verification/resend",{}).status_code,429)
        self.assertEqual(len(mail.outbox),2)

    def test_forgot_generic_response_and_reset_once(self):
        self.register()
        self.post("logout",{})
        before=len(mail.outbox)
        unknown=self.post("password/forgot",{"email":"unknown@example.org"})
        self.assertEqual(unknown.status_code,200)
        self.assertEqual(len(mail.outbox),before)
        known=self.post("password/forgot",{"email":self.data["email"]})
        self.assertEqual(known.status_code,200)
        self.assertIsNone(known.json()["user"])
        data={**self.link(),"password":"New-secure-2026!"}
        self.assertEqual(self.post("password/reset",data).status_code,200)
        self.assertEqual(self.post("password/reset",data).status_code,400)
        self.assertEqual(self.post("login",{"email":self.data["email"],"password":data["password"]}).status_code,200)

    def test_invalid_reset_does_not_change_password(self):
        self.register()
        self.assertEqual(self.post("password/reset",{"uid":"bad","token":"bad","password":"New-secure-2026!"}).status_code,400)
        self.assertTrue(User.objects.get(email=self.data["email"]).check_password(self.data["password"]))

    def test_smtp_failure_does_not_break_signup(self):
        with patch("core.transactional_email.EmailMultiAlternatives.send",side_effect=OSError("unavailable")):
            self.register()
        self.assertEqual(User.objects.count(),1)

    def test_email_actions_require_csrf(self):
        for endpoint in ("verification/confirm","verification/resend","password/forgot","password/reset"):
            self.assertEqual(self.client.post(self.base+endpoint+"/",{},content_type="application/json").status_code,403)
