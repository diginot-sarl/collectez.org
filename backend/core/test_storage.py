from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase
from config.storage_config import media_storage_config
from core.storage import ContaboStorage

class StorageConfigTests(SimpleTestCase):
    def setUp(self):
        self.env={"MEDIA_STORAGE_BACKEND":"contabo","CONTABO_S3_ENDPOINT_URL":"https://eu2.contabostorage.com",
            "CONTABO_S3_TENANT_ID":"testtenant","CONTABO_S3_BUCKET_NAME":"collectez-media",
            "CONTABO_S3_ACCESS_KEY_ID":"fake-access","CONTABO_S3_SECRET_ACCESS_KEY":"fake-secret"}

    def test_local_default_and_production_guard(self):
        self.assertEqual(media_storage_config({},True)["default"]["BACKEND"],"django.core.files.storage.FileSystemStorage")
        with self.assertRaises(ImproperlyConfigured):
            media_storage_config({"MEDIA_STORAGE_BACKEND":"local"},False)

    def test_tenant_required_without_disclosing_secret(self):
        self.env.pop("CONTABO_S3_TENANT_ID")
        with self.assertRaisesMessage(ImproperlyConfigured,"CONTABO_S3_TENANT_ID"):
            media_storage_config(self.env,True)

    def test_config_and_qualified_path(self):
        self.env["CONTABO_S3_PREFIX"]="media/v1"
        config=media_storage_config(self.env,False)
        backend=ContaboStorage(**config["default"]["OPTIONS"])
        self.assertEqual(backend.bucket_name,"collectez-media")
        self.assertEqual(backend.tenant_id,"testtenant")
        self.assertEqual(backend.qualified_object_url("private/a b.webp"),"https://eu2.contabostorage.com/testtenant:collectez-media/media/v1/private/a%20b.webp")
        self.assertEqual(backend.addressing_style,"path")
        self.assertEqual(backend.client_config.signature_version,"s3v4")
        self.assertTrue(backend.querystring_auth)
        self.assertIsNone(backend.default_acl)
        self.assertFalse(backend.file_overwrite)
        self.assertEqual(config["staticfiles"]["BACKEND"],"django.contrib.staticfiles.storage.StaticFilesStorage")

    def test_endpoint_and_bucket_validation(self):
        for endpoint in ("http://eu2.contabostorage.com","https://example.org","https://eu2.contabostorage.com/bucket"):
            with self.subTest(endpoint=endpoint),self.assertRaises(ImproperlyConfigured):
                media_storage_config({**self.env,"CONTABO_S3_ENDPOINT_URL":endpoint},False)
        with self.assertRaises(ImproperlyConfigured):
            media_storage_config({**self.env,"CONTABO_S3_BUCKET_NAME":"tenant:collectez-media"},False)

    def test_no_secret_fallback(self):
        self.env.pop("CONTABO_S3_SECRET_ACCESS_KEY")
        self.env["AWS_SECRET_ACCESS_KEY"]="ambient-secret"
        with self.assertRaisesMessage(ImproperlyConfigured,"CONTABO_S3_SECRET_ACCESS_KEY"):
            media_storage_config(self.env,True)
