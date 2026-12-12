"""ePayLink Checkout Modale v1.1: isolated UAT client; no live payment route."""
import hashlib
import hmac
import json
import os
import re
import time
from decimal import Decimal, InvalidOperation
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from dataclasses import dataclass, field

API="https://server-uat.epaie.link/api/v1"
CHECKOUT="checkout-uat.epaie.link"
MAX_RESPONSE=64*1024

class EpaylinkError(Exception):
    pass

class EpaylinkUnavailable(EpaylinkError):
    """An outcome may be unknown; reconcile before retrying POST."""

class EpaylinkRejected(EpaylinkError):
    def __init__(self,status):
        self.status=status
        super().__init__(f"ePayLink HTTP {status}")

def sign(secret, timestamp, raw):
    digest=hashlib.sha256(raw).hexdigest()
    return hmac.new(secret.encode("utf-8"),f"{timestamp}.{digest}".encode("ascii"),hashlib.sha256).hexdigest()

def verify_signature(secret,timestamp,signature,raw,now=None):
    if not secret or not isinstance(timestamp,str) or not re.fullmatch(r"[0-9]{10}|[0-9]{13}",timestamp):
        return False
    if not isinstance(signature,str) or not re.fullmatch(r"[a-fA-F0-9]{64}",signature):
        return False
    seconds=int(timestamp)/(1000 if len(timestamp)==13 else 1)
    if abs((time.time() if now is None else now)-seconds)>300:
        return False
    return hmac.compare_digest(sign(secret,timestamp,raw),signature.lower())

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None

@dataclass(frozen=True)
class EpaylinkConfig:
    key_id:str=field(repr=False)
    secret_key:str=field(repr=False)

    @classmethod
    def from_env(cls, env=None):
        env=os.environ if env is None else env
        if env.get("EPAYLINK_ENV","uat")!="uat" or env.get("EPAYLINK_UAT_ENABLED")!="1":
            raise EpaylinkError("ePayLink UAT not enabled; production is blocked")
        if not env.get("EPAYLINK_KEY_ID") or not env.get("EPAYLINK_SECRET_KEY"):
            raise EpaylinkError("Missing ePayLink credentials")
        return cls(env["EPAYLINK_KEY_ID"],env["EPAYLINK_SECRET_KEY"])

def amount_string(amount):
    try:
        value=Decimal(str(amount))
        if not value.is_finite() or value<1 or value>Decimal("999999999999.99") or value!=value.quantize(Decimal("0.01")):
            raise ValueError
        return format(value,".2f")
    except (InvalidOperation,ValueError):
        raise EpaylinkError("Invalid amount") from None

def safe_id(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,160}",value):
        raise EpaylinkError("Invalid payment intent ID")
    return value

def validate_checkout(url):
    try:
        parsed=urlsplit(url)
        if parsed.scheme!="https" or parsed.hostname!=CHECKOUT or parsed.port not in (None,443) or parsed.username or parsed.password:
            raise ValueError
    except (TypeError,ValueError,AttributeError):
        raise EpaylinkError("Invalid UAT checkout URL") from None
    return url

class EpaylinkClient:
    def __init__(self,config):
        self.config=config
        self.opener=build_opener(NoRedirect())

    def _request(self,method,path,payload=None,expected=200):
        raw=b"" if payload is None else json.dumps(payload,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8")
        timestamp=str(int(time.time()))
        headers={"Content-Type":"application/json","Accept":"application/json","X-API-Key":self.config.key_id,
            "X-Timestamp":timestamp,"X-Signature":sign(self.config.secret_key,timestamp,raw)}
        req=Request(API+path,data=None if method=="GET" else raw,headers=headers,method=method)
        try:
            with self.opener.open(req,timeout=15) as response:
                if response.status!=expected:
                    raise EpaylinkUnavailable("Unexpected provider response; reconcile")
                body=response.read(MAX_RESPONSE+1)
                if len(body)>MAX_RESPONSE:
                    raise EpaylinkUnavailable("Provider response too large")
                data=json.loads(body)
                if not isinstance(data,dict):
                    raise EpaylinkUnavailable("Unexpected provider response")
                return data
        except HTTPError as exc:
            # Do not propagate provider bodies, signed URLs or request headers.
            if exc.code>=500 or exc.code in (400,408,409,429) or 300<=exc.code<400:
                raise EpaylinkUnavailable("Provider outcome uncertain; reconcile") from None
            raise EpaylinkRejected(exc.code) from None
        except (URLError,TimeoutError,OSError,ValueError):
            raise EpaylinkUnavailable("Provider outcome uncertain; reconcile") from None

    def create_intent(self,reference,amount,currency):
        safe_id(reference)
        if currency not in ("USD","CDF"):
            raise EpaylinkError("Unsupported currency")
        amount=amount_string(amount)
        data=self._request("POST","/payment-intents/",{"external_reference":reference,"amount":amount,"currency":currency},201)
        try:
            safe_id(data.get("id"))
            if data.get("external_reference")!=reference or data.get("currency")!=currency or amount_string(data.get("amount"))!=amount or data.get("status")!="pending":
                raise EpaylinkError("Mismatched payment intent")
            validate_checkout(data.get("checkout_url"))
        except EpaylinkError:
            raise EpaylinkUnavailable("Unverified intent response; reconcile before retry") from None
        return data

    def get_intent(self,intent_id):
        return self._request("GET",f"/payment-intents/{safe_id(intent_id)}/")

    def cancel_intent(self,intent_id):
        return self._request("POST",f"/payment-intents/{safe_id(intent_id)}/cancel/",{})
