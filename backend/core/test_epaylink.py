import hashlib
import hmac
import json
from unittest.mock import patch, MagicMock
from django.test import SimpleTestCase
from .epaylink import EpaylinkConfig,EpaylinkClient,EpaylinkError,EpaylinkUnavailable,sign,verify_signature

class EpaylinkClientTests(SimpleTestCase):
    def config(self):
        return EpaylinkConfig("fake-key","fake-secret")

    def test_sign_exact_raw_body(self):
        raw=b'{"amount":"5.00","currency":"USD"}'
        ts="1797090000"
        canonical=ts+"."+hashlib.sha256(raw).hexdigest()
        expected=hmac.new(b"fake-secret",canonical.encode(),hashlib.sha256).hexdigest()
        self.assertEqual(sign("fake-secret",ts,raw),expected)
        self.assertTrue(verify_signature("fake-secret",ts,expected,raw,now=int(ts)))
        self.assertFalse(verify_signature("fake-secret",ts,expected,raw+b" ",now=int(ts)))

    def test_expiry_and_millisecond_timestamp(self):
        ts="1797090000000"
        signature=sign("fake-secret",ts,b"{}")
        self.assertTrue(verify_signature("fake-secret",ts,signature,b"{}",now=1797090300))
        self.assertFalse(verify_signature("fake-secret",ts,signature,b"{}",now=1797090301))
        self.assertFalse(verify_signature("fake-secret",ts,signature,b"{}",now=1797089699))

    def test_disabled_and_production_rejected(self):
        for env in ({},{"EPAYLINK_ENV":"prod","EPAYLINK_UAT_ENABLED":"1","EPAYLINK_KEY_ID":"x","EPAYLINK_SECRET_KEY":"y"},{"EPAYLINK_UAT_ENABLED":"1"}):
            with self.assertRaises(EpaylinkError):
                EpaylinkConfig.from_env(env)
        config=EpaylinkConfig.from_env({"EPAYLINK_UAT_ENABLED":"1","EPAYLINK_KEY_ID":"credential-id-123","EPAYLINK_SECRET_KEY":"credential-secret-456"})
        self.assertNotIn("credential-id-123",repr(config))
        self.assertNotIn("credential-secret-456",repr(config))

    def test_create_intent_signed_once(self):
        client=EpaylinkClient(self.config())
        response={"id":"intent-1","external_reference":"reference-1","amount":"5.00","currency":"USD","status":"pending","checkout_url":"https://checkout-uat.epaie.link/?q=x&sig=y"}
        mock=MagicMock()
        mock.__enter__.return_value.status=201
        mock.__enter__.return_value.read.return_value=json.dumps(response).encode()
        with patch.object(client.opener,"open",return_value=mock) as call:
            self.assertEqual(client.create_intent("reference-1","5","USD"),response)
        request=call.call_args.args[0]
        headers={k.lower():v for k,v in request.header_items()}
        self.assertEqual(headers["x-signature"],sign("fake-secret",headers["x-timestamp"],request.data))
        self.assertEqual(json.loads(request.data),{"external_reference":"reference-1","amount":"5.00","currency":"USD"})
        self.assertEqual(call.call_count,1)

    def test_mismatch_or_wrong_checkout_host_requires_reconciliation(self):
        client=EpaylinkClient(self.config())
        response={"id":"intent-1","external_reference":"reference-1","amount":"5.00","currency":"USD","status":"pending","checkout_url":"https://checkout.epaie.link/"}
        for row in (response,{**response,"amount":"6.00","checkout_url":"https://checkout-uat.epaie.link/"}):
            with patch.object(client,"_request",return_value=row),self.assertRaises(EpaylinkUnavailable):
                client.create_intent("reference-1","5","USD")

    def test_invalid_amount_currency_or_path_no_network(self):
        client=EpaylinkClient(self.config())
        with patch.object(client,"_request") as call:
            for value in ("NaN","0","-1","1.001"):
                with self.assertRaises(EpaylinkError):
                    client.create_intent("reference-1",value,"USD")
            with self.assertRaises(EpaylinkError):
                client.create_intent("reference-1","5","EUR")
            with self.assertRaises(EpaylinkError):
                client.get_intent("../invalid")
            call.assert_not_called()

    def test_get_signs_empty_body(self):
        client=EpaylinkClient(self.config())
        mock=MagicMock()
        mock.__enter__.return_value.status=200
        mock.__enter__.return_value.read.return_value=b'{}'
        with patch.object(client.opener,"open",return_value=mock) as call:
            client.get_intent("intent-1")
        request=call.call_args.args[0]
        headers={k.lower():v for k,v in request.header_items()}
        self.assertIsNone(request.data)
        self.assertEqual(headers["x-signature"],sign("fake-secret",headers["x-timestamp"],b""))
