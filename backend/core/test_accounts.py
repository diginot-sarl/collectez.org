import json
from django.core.cache import cache
from django.test import Client, TestCase
from .models import User

class AccountTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(enforce_csrf_checks=True)
        self.base = "/api/v1/auth/"
        self.data = {"email":"Alice@Example.org","password":"Strong-pass-2026!","first_name":"Alice","last_name":"Test"}
        self.token = self.client.get(self.base+"session/").json()["csrf_token"]

    def post(self, action, data, token=True, client=None):
        client = client or self.client
        headers = {"HTTP_X_CSRFTOKEN": self.token} if token else {}
        r = client.post(self.base+action+"/", json.dumps(data),content_type="application/json",**headers)
        if r.status_code in (200,201):
            self.token = r.json()["csrf_token"]
        return r

    def register(self):
        r = self.post("signup",self.data)
        self.assertEqual(r.status_code,201,r.content)
        return r

    def test_signup_and_persistent_session(self):
        r=self.register()
        self.assertEqual(r.json()["user"]["email"],"alice@example.org")
        self.assertNotIn("password",r.json()["user"])
        self.assertTrue(r.cookies["sessionid"]["httponly"])
        self.assertEqual(self.client.get(self.base+"session/").json()["user"]["first_name"],"Alice")

    def test_csrf_required_on_anonymous_posts(self):
        for endpoint in ("signup","login","logout","profile","password"):
            self.assertEqual(self.post(endpoint,self.data,token=False).status_code,403)

    def test_login_logout(self):
        self.register()
        self.assertEqual(self.post("logout",{}).status_code,200)
        self.assertIsNone(self.client.get(self.base+"session/").json()["user"])
        self.assertEqual(self.post("login",{"email":self.data["email"],"password":self.data["password"]}).status_code,200)

    def test_duplicate_normalized_email(self):
        self.register()
        self.post("logout",{})
        self.assertEqual(self.post("signup",{**self.data,"email":"alice@example.org"}).status_code,400)
        self.assertEqual(User.objects.count(),1)

    def test_invalid_password_and_credentials(self):
        self.assertEqual(self.post("signup",{**self.data,"password":"123"}).status_code,400)
        self.assertEqual(self.post("login",{"email":self.data["email"],"password":"wrong"}).status_code,401)

    def test_profile_is_private_and_restricts_fields(self):
        data={"first_name":"Aline","last_name":"Test","phone":"+243810000000","is_superuser":True}
        self.assertEqual(self.post("profile",data).status_code,401)
        self.register()
        self.assertEqual(self.post("profile",{**data,"phone":"+33123456789"}).status_code,400)
        self.assertEqual(self.post("profile",data).status_code,200)
        user=User.objects.get()
        self.assertEqual(user.first_name,"Aline")
        self.assertFalse(user.is_superuser)

    def test_change_password_keeps_session(self):
        self.register()
        self.assertEqual(self.post("password",{"current_password":"bad","password":"Another-secure-2026!"}).status_code,400)
        self.assertEqual(self.post("password",{"current_password":self.data["password"],"password":"Another-secure-2026!"}).status_code,200)
        self.assertIsNotNone(self.client.get(self.base+"session/").json()["user"])
        self.post("logout",{})
        self.assertEqual(self.post("login",{"email":self.data["email"],"password":"Another-secure-2026!"}).status_code,200)

    def test_login_limit(self):
        for _ in range(30):
            self.assertEqual(self.post("login",{"email":"unknown@example.org","password":"wrong"}).status_code,401)
        self.assertEqual(self.post("login",{"email":"unknown@example.org","password":"wrong"}).status_code,429)
