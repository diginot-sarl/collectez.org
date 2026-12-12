"""Explicit, opt-in live test. Never print credentials or signed URLs."""
import uuid
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError
from core.storage import ContaboStorage

class Command(BaseCommand):
    help="Check Contabo media storage with a temporary private object (write/read/privacy/delete)."

    def handle(self,*args,**options):
        if not isinstance(default_storage,ContaboStorage):
            raise CommandError("Select MEDIA_STORAGE_BACKEND=contabo first.")
        key=None
        payload=b"collectez-storage-check"
        try:
            key=default_storage.save(f"_health/{uuid.uuid4().hex}.txt",ContentFile(payload))
            with default_storage.open(key,"rb") as file:
                if file.read()!=payload:
                    raise CommandError("Stored content differs.")
            # Contabo uses tenant:bucket in public sharing URLs. Check the qualified
            # path anonymously, without exposing the URL or access keys.
            try:
                with urlopen(Request(default_storage.qualified_object_url(key),method="GET"),timeout=10):
                    raise CommandError("Unsafe bucket: temporary object accessible anonymously.")
            except HTTPError as exc:
                if exc.code not in (403,404):
                    raise CommandError(f"Privacy probe returned unexpected HTTP {exc.code}.") from None
            default_storage.delete(key)
            if default_storage.exists(key):
                raise CommandError("Temporary object still exists.")
            key=None
        except CommandError:
            raise
        except Exception as exc:
            raise CommandError(f"Storage probe failed ({type(exc).__name__}); check endpoint, tenant, bucket and permissions.") from None
        finally:
            if key:
                try:
                    default_storage.delete(key)
                except Exception:
                    self.stderr.write("Temporary object cleanup failed; inspect the _health/ prefix.")
        self.stdout.write(self.style.SUCCESS("Contabo write/read/anonymous denial/delete verified."))
