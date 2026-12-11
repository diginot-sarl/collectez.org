"""Transaction email with state-bound tokens and links built from trusted settings."""
import logging
from urllib.parse import urlencode, urlsplit
from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator, default_token_generator
from django.core.mail import EmailMultiAlternatives
from django.utils.encoding import force_bytes
from django.utils.html import format_html
from django.utils.http import urlsafe_base64_encode

logger = logging.getLogger(__name__)

class EmailVerificationToken(PasswordResetTokenGenerator):
    key_salt = "collectez.email-verification.v1"

    def _make_hash_value(self, user, timestamp):
        return f"{user.pk}|{user.password}|{user.email}|{user.email_verified_at}|{timestamp}"

    def check_token(self, user, token):
        # Separate lifetime from Django's reset-token setting.
        if not user or not token:
            return False
        from django.utils.http import base36_to_int
        try:
            ts = base36_to_int(token.split("-")[0])
        except (ValueError, IndexError):
            return False
        age = self._num_seconds(self._now()) - ts
        if age < 0 or age > settings.EMAIL_VERIFICATION_TIMEOUT:
            return False
        from django.utils.crypto import constant_time_compare
        return any(constant_time_compare(self._make_token_with_timestamp(user, ts, secret), token)
                   for secret in [self.secret, *self.secret_fallbacks])

verification_token = EmailVerificationToken()

def action_link(user, path, generator):
    base = settings.PUBLIC_SITE_URL
    parts = urlsplit(base)
    if parts.scheme not in {"https", "http"} or not parts.netloc or parts.username or parts.password or parts.query or parts.fragment or parts.path:
        raise ValueError("Invalid public site origin")
    # Fragments are not transmitted to servers or referers.
    fragment = urlencode({"uid": urlsafe_base64_encode(force_bytes(user.pk)), "token": generator.make_token(user)})
    return f"{base}/{path}#{fragment}"

def send_action(user, subject, text, label, path, generator):
    try:
        link = action_link(user, path, generator)
        body = f"Bonjour,\n\n{text}\n\n{link}\n\nSi vous n'êtes pas à l'origine de cette demande, ignorez ce message.\n\nCollectez.org"
        html = format_html(
            '<div style="font-family:Arial,sans-serif;color:#131513;max-width:540px;margin:auto;padding:24px"><h2>collectez.org</h2><p>Bonjour,</p><p>{}</p><p><a style="display:inline-block;background:#C5E979;color:#14351E;padding:14px 24px;border-radius:12px;text-decoration:none;font-weight:bold" href="{}">{}</a></p><p>Si vous n’êtes pas à l’origine de cette demande, ignorez ce message.</p><hr><p>Collectez.org · République démocratique du Congo</p></div>',
            text, link, label)
        message = EmailMultiAlternatives(subject, body, settings.DEFAULT_FROM_EMAIL, [user.email])
        message.attach_alternative(str(html), "text/html")
        return message.send(fail_silently=False) == 1
    except Exception:
        # Do not include recipient, exception payload, credentials or token in logs.
        logger.warning("Transactional email delivery failed: %s", path)
        return False

def send_verification(user):
    return send_action(user, "Confirmez votre adresse email — Collectez.org",
        "Confirmez votre adresse email dans les 24 heures. Connectez-vous au compte concerné avant de confirmer.",
        "Confirmer mon email", "verify-email", verification_token)

def send_reset(user):
    return send_action(user, "Réinitialisez votre mot de passe — Collectez.org",
        "Vous pouvez choisir un nouveau mot de passe dans l’heure qui suit cette demande.",
        "Réinitialiser mon mot de passe", "reset-password", default_token_generator)

def send_organization_invitation(invitation, token):
    try:
        base=settings.PUBLIC_SITE_URL
        parts=urlsplit(base)
        if parts.scheme not in {"https","http"} or not parts.netloc or parts.username or parts.password or parts.query or parts.fragment or parts.path:
            raise ValueError("Invalid public site origin")
        link=f"{base}/accept-invitation#"+urlencode({"token":token})
        text=f"Vous êtes invité à rejoindre {invitation.organization.name} sur Collectez.org en tant que {invitation.get_role_display()}. Ce lien est valable sept jours. Connectez-vous avec l'adresse invitée et vérifiez votre email avant d'accepter."
        body=f"Bonjour,\n\n{text}\n\n{link}\n\nSi cette invitation ne vous concerne pas, ignorez ce message."
        html=format_html('<div style="font-family:Arial,sans-serif;max-width:540px;margin:auto;padding:24px;color:#131513"><h2>collectez.org</h2><h3>Invitation à rejoindre une organisation</h3><p>{}</p><p><a href="{}" style="display:inline-block;background:#C5E979;color:#14351E;padding:14px 24px;border-radius:12px;text-decoration:none;font-weight:bold">Accepter l’invitation</a></p><p>Si cette invitation ne vous concerne pas, ignorez ce message.</p></div>',text,link)
        message=EmailMultiAlternatives("Invitation à rejoindre une organisation — Collectez.org",body,settings.DEFAULT_FROM_EMAIL,[invitation.email])
        message.attach_alternative(str(html),"text/html")
        return message.send(fail_silently=False)==1
    except Exception:
        logger.warning("Organization invitation delivery failed")
        return False
