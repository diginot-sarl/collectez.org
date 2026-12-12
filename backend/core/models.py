import uuid
from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models, IntegrityError, transaction
from django.db.models import Q
from django.utils.crypto import salted_hmac
from .contribution_codes import generate_numeric_contribution_code

phone_validator = RegexValidator(r"^\+243[0-9]{9}$", "Indiquez un numéro congolais au format +243 suivi de 9 chiffres.")

class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("Email requis")
        user = self.model(email=self.normalize_email(email).lower(), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        if not extra["is_staff"] or not extra["is_superuser"]:
            raise ValueError("Un superutilisateur doit avoir les droits administrateur.")
        return self.create_user(email, password, **extra)

class User(AbstractUser):
    username = None
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=13, validators=[phone_validator], blank=True)
    email_verified_at = models.DateTimeField(null=True, blank=True)
    avatar_key = models.CharField(max_length=255, blank=True, editable=False)
    session_version = models.PositiveBigIntegerField(default=0, editable=False)
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    objects = UserManager()

    def _get_session_auth_hash(self, secret=None):
        if not self.session_version:
            return super()._get_session_auth_hash(secret=secret)
        return salted_hmac("django.contrib.auth.models.AbstractBaseUser.get_session_auth_hash",
            f"{self.password}:{self.session_version}",secret=secret,algorithm="sha256").hexdigest()

class Organization(models.Model):
    name = models.CharField(max_length=160)
    handle = models.SlugField(max_length=60, unique=True, null=True, blank=True)
    logo_key = models.CharField(max_length=255, blank=True, editable=False)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

class OrganizationMembership(models.Model):
    class Role(models.TextChoices):
        OWNER = "owner", "Propriétaire"
        ADMIN = "admin", "Administrateur"
        EDITOR = "editor", "Gestionnaire"
        VIEWER = "viewer", "Lecteur"
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="memberships")
    role = models.CharField(max_length=12, choices=Role.choices)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["organization", "user"], name="unique_org_member")]

class OrganizationInvitation(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE)
    email = models.EmailField()
    role = models.CharField(max_length=12, choices=OrganizationMembership.Role.choices)
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    invited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="organization_invitations_sent")

class CampaignType(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    active = models.BooleanField(default=True)

class Campaign(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Brouillon"
        PUBLISHED = "published", "Publiée"
        CLOSED = "closed", "Clôturée"
        SUSPENDED = "suspended", "Suspendue"
        DISCARDED = "discarded", "Brouillon supprimé"
    class Currency(models.TextChoices):
        CDF = "CDF", "Franc congolais"
        USD = "USD", "Dollar américain"
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="campaigns")
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, null=True, blank=True)
    campaign_type = models.ForeignKey(CampaignType, on_delete=models.PROTECT)
    title = models.CharField(max_length=160)
    slug = models.SlugField(unique=True, max_length=180)
    description = models.TextField()
    goal = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(1)])
    currency = models.CharField(max_length=3, choices=Currency.choices)
    reception_phone = models.CharField(max_length=13, validators=[phone_validator], blank=True)
    cover_url = models.URLField(blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(goal__gt=0), name="positive_campaign_goal"),
            models.CheckConstraint(condition=~Q(status="published") | (Q(reception_phone__regex=r"^\+243[0-9]{9}$") & Q(published_at__isnull=False)), name="published_campaign_requires_phone"),
        ]

class Contributor(models.Model):
    campaign = models.ForeignKey(Campaign, on_delete=models.PROTECT, related_name="contributors")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    display_name = models.CharField(max_length=120, blank=True)
    anonymous = models.BooleanField(default=True)

class PaymentQuerySet(models.QuerySet):
    def create(self, **kwargs):
        # Explicit codes are never silently replaced. Retry generated-code
        # collisions only, with a savepoint for each attempted insert.
        if "contribution_code" in kwargs:
            return super().create(**kwargs)
        self._for_write = True
        for _ in range(8):
            code = generate_numeric_contribution_code()
            try:
                with transaction.atomic(using=self.db):
                    return super().create(contribution_code=code, **kwargs)
            except IntegrityError:
                if not self.filter(contribution_code=code).exists():
                    raise
        raise IntegrityError("Could not allocate a unique contribution code")

class Payment(models.Model):
    contribution_code = models.CharField(max_length=10, unique=True, editable=False, default=generate_numeric_contribution_code)
    objects = PaymentQuerySet.as_manager()
    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        CONFIRMED = "confirmed", "Confirmé"
        FAILED = "failed", "Échoué"
        REFUNDED = "refunded", "Remboursé"
    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    contributor = models.ForeignKey(Contributor, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(1)])
    currency = models.CharField(max_length=3, choices=Campaign.Currency.choices)
    provider_reference = models.CharField(max_length=160, null=True, blank=True, unique=True)
    public_name = models.CharField(max_length=120, blank=True, default="")
    hide_amount = models.BooleanField(default=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0), name="positive_payment_amount"), models.CheckConstraint(condition=Q(contribution_code__regex=r"^[1-9][0-9]{9}$"), name="payment_code_ten_digits")]

class Message(models.Model):
    payment = models.OneToOneField(Payment, on_delete=models.PROTECT, null=True, blank=True, related_name="support_message")
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    text = models.TextField(max_length=2000)
    approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    text = models.CharField(max_length=255)
    event_key = models.CharField(max_length=180, null=True, blank=True)
    email_state = models.CharField(max_length=12, default="none")
    email_updated_at = models.DateTimeField(null=True, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["user","event_key"],name="unique_notification_event")]

class CampaignMedia(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="media")
    caption = models.CharField(max_length=200, blank=True)
    position = models.PositiveSmallIntegerField(default=0)
    variants = models.JSONField(default=list, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["position", "created_at", "id"]
        constraints = [models.UniqueConstraint(fields=["campaign", "position"], name="unique_campaign_media_position")]

class CampaignAudit(models.Model):
    campaign = models.ForeignKey(Campaign, on_delete=models.PROTECT, related_name="audit_events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=40)
    changed_fields = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created_at", "-pk"]

class PaymentIntent(models.Model):
    """Sandbox intent reservation; never counted as a confirmed contribution."""
    class State(models.TextChoices):
        CREATING = "creating", "Création en cours"
        READY = "ready", "Checkout disponible"
        UNCERTAIN = "uncertain", "Rapprochement requis"
        REJECTED = "rejected", "Création refusée"
        SUCCEEDED = "succeeded", "Paiement de test confirmé"
        FAILED = "failed", "Échec vérifié"
        CANCELLED = "cancelled", "Annulation vérifiée"
        EXPIRED = "expired", "Expiration vérifiée"
    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    idempotency_key = models.UUIDField(unique=True, editable=False)
    scope = models.CharField(max_length=80, editable=False)
    campaign = models.ForeignKey(Campaign, on_delete=models.PROTECT, related_name="payment_intents")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(1)])
    currency = models.CharField(max_length=3, choices=Campaign.Currency.choices)
    intended_reception_phone = models.CharField(max_length=13, editable=False)
    environment = models.CharField(max_length=12, default="uat", editable=False)
    state = models.CharField(max_length=12, choices=State.choices, default=State.CREATING)
    provider_intent_id = models.CharField(max_length=160, unique=True, null=True, blank=True, editable=False)
    checkout_url = models.TextField(blank=True, editable=False)
    provider_transaction_id = models.CharField(max_length=160, unique=True, null=True, blank=True, editable=False)
    provider_payment_id = models.CharField(max_length=160, unique=True, null=True, blank=True, editable=False)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    last_checked_at = models.DateTimeField(null=True, blank=True)
    cancellation_requested_at = models.DateTimeField(null=True, blank=True)
    provider_status = models.CharField(max_length=40, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(amount__gte=1), name="intent_minimum_amount"),
            models.CheckConstraint(condition=Q(environment="uat"), name="intent_uat_only"),
            models.UniqueConstraint(fields=["scope","campaign"], condition=Q(state__in=["creating","ready","uncertain"]), name="one_open_intent_per_scope_campaign"),
        ]

class PaymentWebhookEvent(models.Model):
    intent = models.ForeignKey(PaymentIntent, on_delete=models.PROTECT, related_name="webhook_events")
    body_digest = models.CharField(max_length=64, unique=True, editable=False)
    provider_status = models.CharField(max_length=40)
    received_at = models.DateTimeField(auto_now_add=True)

class PaymentReconciliation(models.Model):
    intent = models.ForeignKey(PaymentIntent, on_delete=models.PROTECT, related_name="reconciliations")
    action = models.CharField(max_length=16)
    outcome = models.CharField(max_length=40)
    created_at = models.DateTimeField(auto_now_add=True)

class CampaignUpdate(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey(Campaign, on_delete=models.PROTECT, related_name="updates")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    title = models.CharField(max_length=160)
    text = models.TextField(max_length=6000)
    video_url = models.URLField(max_length=500, blank=True)
    variants = models.JSONField(default=list, editable=False)
    visible = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["-created_at", "-pk"]

class PlatformAudit(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="platform_audits")
    action = models.CharField(max_length=60)
    target_type = models.CharField(max_length=40)
    target_id = models.CharField(max_length=80)
    reason = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created_at", "-pk"]

class SupportCase(models.Model):
    class Kind(models.TextChoices):
        REPORT = "report", "Signalement"
        REFUND = "refund", "Demande de remboursement"
        DISPUTE = "dispute", "Litige"
    class State(models.TextChoices):
        OPEN = "open", "Nouveau"
        REVIEW = "review", "En cours"
        CLOSED = "closed", "Clôturé"
    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    requester = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="support_cases")
    campaign = models.ForeignKey(Campaign,on_delete=models.PROTECT,related_name="support_cases")
    payment = models.ForeignKey(Payment,on_delete=models.PROTECT,null=True,blank=True,related_name="support_cases")
    kind = models.CharField(max_length=12,choices=Kind.choices)
    state = models.CharField(max_length=12,choices=State.choices,default=State.OPEN)
    description = models.TextField(max_length=2000)
    resolution = models.CharField(max_length=500,blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        constraints = [
            models.CheckConstraint(condition=(Q(kind="report",payment__isnull=True)|Q(kind__in=["refund","dispute"],payment__isnull=False)),name="support_case_payment_kind"),
            models.UniqueConstraint(fields=["requester","campaign","kind"],condition=Q(kind="report",state__in=["open","review"]),name="one_open_campaign_report"),
            models.UniqueConstraint(fields=["payment","kind"],condition=Q(payment__isnull=False,state__in=["open","review"]),name="one_open_payment_case"),
        ]
