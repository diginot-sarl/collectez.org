"""Private Contabo S3 backend; application URLs are served by authorized Django views."""
from urllib.parse import quote
from botocore.config import Config
from storages.backends.s3 import S3Storage

class ContaboStorage(S3Storage):
    def __init__(self, tenant_id, **kwargs):
        self.tenant_id=tenant_id
        # Same-tenant authenticated SDK requests use the bare bucket name.
        # The tenant-qualified path is used for diagnostics, never for public access.
        kwargs.update(default_acl=None,querystring_auth=True,file_overwrite=False,
            addressing_style="path",signature_version="s3v4",use_ssl=True,verify=True,
            custom_domain=None,max_memory_size=2*1024*1024,
            client_config=Config(signature_version="s3v4",s3={"addressing_style":"path"},
                connect_timeout=5,read_timeout=15,retries={"mode":"standard","total_max_attempts":3},
                request_checksum_calculation="when_required",response_checksum_validation="when_required"))
        super().__init__(**kwargs)

    @property
    def qualified_bucket_url(self):
        return f"{self.endpoint_url}/{quote(self.tenant_id,safe='')}:{quote(self.bucket_name,safe='')}"

    def qualified_object_url(self,key):
        # For unsigned privacy probes only; not returned to browsers.
        name="/".join(part for part in (self.location,key) if part)
        return self.qualified_bucket_url+"/"+quote(name,safe="/")
