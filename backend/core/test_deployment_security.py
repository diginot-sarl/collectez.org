from unittest.mock import patch
from django.test import TestCase,Client
from django.core.cache import cache

class DeploymentSecurityTests(TestCase):
    def test_ready_returns_status_only(self):
        r=self.client.get("/health/ready/")
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json(),{"status":"ok"})
        self.assertIn("no-store",r["Cache-Control"])
    def test_unavailable_cache_returns_sanitized_error(self):
        with patch("core.deployment_views.cache.set",side_effect=RuntimeError("private-connection-string")):
            r=self.client.get("/health/ready/")
        self.assertEqual(r.status_code,503)
        self.assertEqual(r.json(),{"status":"unavailable"})
        self.assertNotIn("private-connection",r.content.decode())
    def test_anonymous_sensitive_routes_and_headers(self):
        c=Client(enforce_csrf_checks=True)
        for path in ("account/data-export/","account/notifications/read/","backoffice/payments/export/"):
            r=c.post("/api/v1/"+path,{},content_type="application/json")
            self.assertEqual(r.status_code,403)
        r=c.get("/api/v1/auth/session/")
        self.assertEqual(r["X-Frame-Options"],"DENY")
        self.assertEqual(r["X-Content-Type-Options"],"nosniff")
        self.assertIn("no-store",r["Cache-Control"])
