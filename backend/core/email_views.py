from django.contrib.auth import logout
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.utils.http import urlsafe_base64_decode
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST
from rest_framework import serializers
from .account_views import parse, response, rate_limit, auth_required
from .models import User
from .transactional_email import send_verification, send_reset, verification_token
import hashlib

class EmailRequest(serializers.Serializer):
    email = serializers.EmailField(max_length=254)

class TokenRequest(serializers.Serializer):
    uid = serializers.CharField(max_length=64)
    token = serializers.CharField(max_length=128)

class ResetRequest(TokenRequest):
    password = serializers.CharField(max_length=256, trim_whitespace=False)

def find_user(uid, lock=False):
    try:
        pk = int(urlsafe_base64_decode(uid).decode())
        if not 0 < pk <= 2**63 - 1:
            return None
        qs = User.objects.select_for_update() if lock else User.objects
        return qs.filter(pk=pk, is_active=True).first()
    except (ValueError, TypeError, OverflowError, UnicodeError):
        return None

def invalid_token():
    return JsonResponse({"detail": "Lien invalide, expiré ou déjà utilisé."}, status=400)

def email_cooldown(email, action):
    digest = hashlib.sha256(email.lower().encode()).hexdigest()
    return cache.add(f"email:{action}:{digest}", 1, timeout=60)

@never_cache
@require_POST
@csrf_protect
def resend_verification(request):
    error = auth_required(request)
    if error is not None:
        return error
    if request.user.email_verified_at:
        return response(request)
    blocked = rate_limit(request, "verify-send", 10)
    if blocked is not None:
        return blocked
    if not email_cooldown(request.user.email, "verify"):
        return JsonResponse({"detail":"Attendez une minute avant de demander un nouveau lien."},status=429)
    if not send_verification(request.user):
        return JsonResponse({"detail":"Envoi indisponible. Réessayez plus tard."}, status=503)
    return response(request)

@never_cache
@require_POST
@csrf_protect
def verify_email(request):
    error = auth_required(request)
    if error is not None:
        return error
    blocked = rate_limit(request, "verify", 20)
    if blocked is not None:
        return blocked
    data, error = parse(request, TokenRequest)
    if error is not None:
        return error
    with transaction.atomic():
        user = find_user(data["uid"], lock=True)
        if not user or user.pk != request.user.pk or user.email_verified_at or not verification_token.check_token(user, data["token"]):
            return invalid_token()
        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified_at"])
        request.user = user
    return response(request)

@never_cache
@require_POST
@csrf_protect
def forgot_password(request):
    blocked = rate_limit(request, "forgot", 12)
    if blocked is not None:
        return blocked
    data, error = parse(request, EmailRequest)
    if error is not None:
        return error
    email = data["email"].strip().lower()
    if email_cooldown(email, "reset"):
        user = User.objects.filter(email=email,is_active=True).first()
        # Never disclose whether the email exists or SMTP succeeded.
        if user and user.has_usable_password():
            send_reset(user)
    return response(request)

@never_cache
@require_POST
@csrf_protect
def reset_password(request):
    blocked = rate_limit(request, "reset", 20)
    if blocked is not None:
        return blocked
    data, error = parse(request, ResetRequest)
    if error is not None:
        return error
    with transaction.atomic():
        user = find_user(data["uid"], lock=True)
        if not user or not user.has_usable_password() or not default_token_generator.check_token(user, data["token"]):
            return invalid_token()
        try:
            validate_password(data["password"], user)
        except ValidationError as exc:
            return JsonResponse({"errors":{"password":exc.messages}},status=400)
        user.set_password(data["password"])
        user.save(update_fields=["password"])
    # Existing sessions become invalid through Django's password-based session hash.
    logout(request)
    return response(request)
