"""Exercise cookie persistence and CSRF through the running Next.js proxy."""
import json
from http.cookiejar import CookieJar
from urllib.request import build_opener, HTTPCookieProcessor, Request
from urllib.error import HTTPError

base = "http://127.0.0.1:3000"
opener = build_opener(HTTPCookieProcessor(CookieJar()))
def call(path, data=None, token=None, expected=200):
    headers = {}
    if data is not None:
        headers = {"Content-Type": "application/json", "Origin": base}
        if token:
            headers["X-CSRFToken"] = token
    req = Request(base + "/api/v1/auth/" + path, data=None if data is None else json.dumps(data).encode(), headers=headers)
    try:
        with opener.open(req, timeout=15) as r:
            assert r.status == expected, (r.status, expected)
            return json.load(r)
    except HTTPError as exc:
        assert exc.code == expected, (exc.code, expected, exc.read())
token = call("session")["csrf_token"]
payload = {"email":"ci@example.org","password":"Strong-ci-pass-2026!","first_name":"Test","last_name":"CI"}
call("signup",payload,expected=403)
created = call("signup",payload,token,201)
assert created["user"]["email"] == payload["email"]
assert call("session")["user"]["email"] == payload["email"]
call("logout",{},created["csrf_token"])
assert call("session")["user"] is None
print("Same-origin session and CSRF smoke test passed.")
