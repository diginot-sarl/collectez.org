"""Storage configuration without implicit AWS credential discovery."""
import re
from urllib.parse import urlsplit
from django.core.exceptions import ImproperlyConfigured

def media_storage_config(env, debug):
    mode=env.get("MEDIA_STORAGE_BACKEND", "local" if debug else "contabo").strip()
    static={"BACKEND":"django.contrib.staticfiles.storage.StaticFilesStorage"}
    if mode=="local":
        if not debug:
            raise ImproperlyConfigured("Local media storage is only allowed in debug; configure Contabo.")
        return {"default":{"BACKEND":"django.core.files.storage.FileSystemStorage"},"staticfiles":static}
    if mode!="contabo":
        raise ImproperlyConfigured("MEDIA_STORAGE_BACKEND must be local or contabo")
    keys=("CONTABO_S3_ENDPOINT_URL","CONTABO_S3_TENANT_ID","CONTABO_S3_BUCKET_NAME","CONTABO_S3_ACCESS_KEY_ID","CONTABO_S3_SECRET_ACCESS_KEY")
    values={key:env.get(key,"").strip() for key in keys}
    missing=[key for key,value in values.items() if not value]
    if missing:
        raise ImproperlyConfigured("Missing Contabo storage settings: "+", ".join(missing))
    endpoint=values[keys[0]].rstrip("/")
    url=urlsplit(endpoint)
    if url.scheme!="https" or not url.hostname or not url.hostname.endswith(".contabostorage.com") or url.username or url.password or url.port not in (None,443) or url.path or url.query or url.fragment:
        raise ImproperlyConfigured("CONTABO_S3_ENDPOINT_URL must be a Contabo HTTPS origin")
    tenant=values[keys[1]]
    bucket=values[keys[2]]
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",tenant):
        raise ImproperlyConfigured("Invalid CONTABO_S3_TENANT_ID")
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]",bucket) or ".." in bucket:
        raise ImproperlyConfigured("CONTABO_S3_BUCKET_NAME must be the unqualified S3 bucket name")
    region=env.get("CONTABO_S3_REGION","us-east-1").strip()
    if not region:
        raise ImproperlyConfigured("CONTABO_S3_REGION cannot be empty")
    prefix=env.get("CONTABO_S3_PREFIX","").strip("/")
    if prefix and any(not re.fullmatch(r"[A-Za-z0-9_-]+",part) for part in prefix.split("/")):
        raise ImproperlyConfigured("Invalid CONTABO_S3_PREFIX")
    return {"default":{"BACKEND":"core.storage.ContaboStorage","OPTIONS":{
        "tenant_id":tenant,"bucket_name":bucket,"endpoint_url":endpoint,
        "access_key":values[keys[3]],"secret_key":values[keys[4]],
        "region_name":region,"location":prefix,
    }},"staticfiles":static}
