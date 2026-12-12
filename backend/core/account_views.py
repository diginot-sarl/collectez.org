"""Same-origin cookie sessions. Public POST endpoints use Django CSRF, not DRF's anonymous exemption."""
import json
import hashlib
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_POST
from rest_framework import serializers
from .models import User, phone_validator
from .transactional_email import send_verification
from .notification_service import enqueue

class Credentials(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(max_length=256, trim_whitespace=False)

class Signup(Credentials):
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)

class Profile(serializers.Serializer):
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=13, allow_blank=True, validators=[phone_validator])

class PasswordChange(serializers.Serializer):
    current_password = serializers.CharField(max_length=256, trim_whitespace=False)
    password = serializers.CharField(max_length=256, trim_whitespace=False)

def user_data(user):
    if not user.is_authenticated:
        return None
    return {"id": user.pk, "email": user.email, "first_name": user.first_name,
        "last_name": user.last_name, "phone": user.phone, "email_verified": user.email_verified_at is not None,
        "has_avatar": bool(user.avatar_key), "can_access_backoffice": bool(user.is_staff and user.is_active and (user.is_superuser or any(user.has_perm("core.view_"+name) for name in ("user","organization","campaign","payment","paymentintent","platformaudit","campaigntype","supportcase"))))}

def response(request, status=200):
    return JsonResponse({"user": user_data(request.user), "csrf_token": get_token(request)}, status=status)

def parse(request, cls, max_bytes=8192):
    try:
        if request.content_type != "application/json" or len(request.body) > max_bytes:
            return None, JsonResponse({"detail": "Requête JSON invalide."}, status=400)
        data = json.loads(request.body)
        if not isinstance(data, dict):
            raise ValueError
    except (ValueError, UnicodeError):
        return None, JsonResponse({"detail": "Requête JSON invalide."}, status=400)
    form = cls(data=data)
    if not form.is_valid():
        return None, JsonResponse({"errors": form.errors}, status=400)
    return form.validated_data, None

def rate_limit(request, action, limit):
    # Shared Redis in Compose. REMOTE_ADDR is deliberately conservative behind a proxy;
    # configure a verified client-IP trust chain and edge limits before production.
    ip = request.META.get("REMOTE_ADDR", "unknown")
    key = "auth:" + action + ":" + hashlib.sha256(ip.encode()).hexdigest()
    if cache.add(key, 1, timeout=300):
        return None
    try:
        count = cache.incr(key)
    except ValueError:
        cache.add(key, 1, timeout=300)
        count = 1
    if count > limit:
        result = JsonResponse({"detail": "Trop de tentatives. Réessayez dans quelques minutes."}, status=429)
        result["Retry-After"] = "300"
        return result
    return None

def auth_required(request):
    if not request.user.is_authenticated:
        return JsonResponse({"detail": "Connexion requise."}, status=401)
    return None

@never_cache
@require_GET
def session(request):
    return response(request)

@never_cache
@require_POST
@csrf_protect
def signup(request):
    if request.user.is_authenticated:
        return JsonResponse({"detail": "Vous êtes déjà connecté."}, status=409)
    blocked = rate_limit(request, "signup", 15)
    if blocked is not None:
        return blocked
    data, error = parse(request, Signup)
    if error is not None:
        return error
    email = data["email"].strip().lower()
    candidate = User(email=email, first_name=data["first_name"], last_name=data["last_name"])
    try:
        validate_password(data["password"], candidate)
    except ValidationError as exc:
        return JsonResponse({"errors": {"password": exc.messages}}, status=400)
    try:
        with transaction.atomic():
            user = User.objects.create_user(email=email, password=data["password"],
                first_name=data["first_name"], last_name=data["last_name"])
    except IntegrityError:
        return JsonResponse({"detail": "Inscription impossible avec ces informations."}, status=400)
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    send_verification(user)
    enqueue(user.pk,"welcome","Bienvenue sur Collectez.org !")
    return response(request, 201)

@never_cache
@require_POST
@csrf_protect
def signin(request):
    blocked = rate_limit(request, "login", 30)
    if blocked is not None:
        return blocked
    data, error = parse(request, Credentials)
    if error is not None:
        return error
    user = authenticate(request, email=data["email"].strip().lower(), password=data["password"])
    if user is None:
        return JsonResponse({"detail": "Adresse email ou mot de passe incorrect."}, status=401)
    login(request, user)
    return response(request)

@never_cache
@require_POST
@csrf_protect
def signout(request):
    logout(request)
    return response(request)

@never_cache
@require_POST
@csrf_protect
def profile(request):
    error = auth_required(request)
    if error is not None:
        return error
    data, error = parse(request, Profile)
    if error is not None:
        return error
    user = request.user
    for key in ("first_name", "last_name", "phone"):
        setattr(user, key, data[key])
    user.save(update_fields=["first_name", "last_name", "phone"])
    return response(request)

@never_cache
@require_POST
@csrf_protect
def password_change(request):
    error = auth_required(request)
    if error is not None:
        return error
    blocked = rate_limit(request, "password", 15)
    if blocked is not None:
        return blocked
    data, error = parse(request, PasswordChange)
    if error is not None:
        return error
    user = request.user
    if not user.check_password(data["current_password"]):
        return JsonResponse({"detail": "Mot de passe actuel incorrect."}, status=400)
    try:
        validate_password(data["password"], user)
    except ValidationError as exc:
        return JsonResponse({"errors": {"password": exc.messages}}, status=400)
    user.set_password(data["password"])
    user.save(update_fields=["password"])
    update_session_auth_hash(request, user)
    return response(request)
