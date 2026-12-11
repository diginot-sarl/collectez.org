# Initial migration prepared from core.models; validate with makemigrations --check.
import uuid
import django.core.validators
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models

PHONE = django.core.validators.RegexValidator(
    r"^\+243[0-9]{9}$", "Indiquez un numéro congolais au format +243 suivi de 9 chiffres."
)
ROLES = [("owner", "Propriétaire"), ("admin", "Administrateur"), ("editor", "Gestionnaire"), ("viewer", "Lecteur")]
CURRENCIES = [("CDF", "Franc congolais"), ("USD", "Dollar américain")]

def pk():
    return models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")

class Migration(migrations.Migration):
    initial = True
    dependencies = [("auth", "0012_alter_user_first_name_max_length")]
    operations = [
        migrations.CreateModel(name="User", fields=[
            ("id", pk()),
            ("password", models.CharField(max_length=128, verbose_name="password")),
            ("last_login", models.DateTimeField(blank=True, null=True, verbose_name="last login")),
            ("is_superuser", models.BooleanField(default=False, help_text="Designates that this user has all permissions without explicitly assigning them.", verbose_name="superuser status")),
            ("first_name", models.CharField(blank=True, max_length=150, verbose_name="first name")),
            ("last_name", models.CharField(blank=True, max_length=150, verbose_name="last name")),
            ("is_staff", models.BooleanField(default=False, help_text="Designates whether the user can log into this admin site.", verbose_name="staff status")),
            ("is_active", models.BooleanField(default=True, help_text="Designates whether this user should be treated as active. Unselect this instead of deleting accounts.", verbose_name="active")),
            ("date_joined", models.DateTimeField(default=django.utils.timezone.now, verbose_name="date joined")),
            ("email", models.EmailField(max_length=254, unique=True)),
            ("phone", models.CharField(blank=True, max_length=13, validators=[PHONE])),
            ("groups", models.ManyToManyField(blank=True, help_text="The groups this user belongs to. A user will get all permissions granted to each of their groups.", related_name="user_set", related_query_name="user", to="auth.group", verbose_name="groups")),
            ("user_permissions", models.ManyToManyField(blank=True, help_text="Specific permissions for this user.", related_name="user_set", related_query_name="user", to="auth.permission", verbose_name="user permissions")),
        ], options={"verbose_name": "user", "verbose_name_plural": "users", "abstract": False}),
        migrations.CreateModel(name="CampaignType", fields=[
            ("id", pk()), ("name", models.CharField(max_length=100)),
            ("slug", models.SlugField(unique=True)), ("active", models.BooleanField(default=True)),
        ]),
        migrations.CreateModel(name="Organization", fields=[
            ("id", pk()), ("name", models.CharField(max_length=160)),
            ("description", models.TextField(blank=True)), ("created_at", models.DateTimeField(auto_now_add=True)),
            ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="OrganizationMembership", fields=[
            ("id", pk()), ("role", models.CharField(choices=ROLES, max_length=12)),
            ("organization", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="memberships", to="core.organization")),
            ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="memberships", to=settings.AUTH_USER_MODEL)),
        ], options={"constraints": [models.UniqueConstraint(fields=("organization", "user"), name="unique_org_member")]}),
        migrations.CreateModel(name="OrganizationInvitation", fields=[
            ("id", pk()), ("email", models.EmailField(max_length=254)),
            ("role", models.CharField(choices=ROLES, max_length=12)),
            ("token_hash", models.CharField(max_length=64, unique=True)),
            ("expires_at", models.DateTimeField()), ("accepted_at", models.DateTimeField(blank=True, null=True)),
            ("organization", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="core.organization")),
        ]),
        migrations.CreateModel(name="Campaign", fields=[
            ("id", pk()), ("title", models.CharField(max_length=160)),
            ("slug", models.SlugField(max_length=180, unique=True)), ("description", models.TextField()),
            ("goal", models.DecimalField(decimal_places=2, max_digits=14, validators=[django.core.validators.MinValueValidator(1)])),
            ("currency", models.CharField(choices=CURRENCIES, max_length=3)),
            ("reception_phone", models.CharField(blank=True, max_length=13, validators=[PHONE])),
            ("cover_url", models.URLField(blank=True)),
            ("status", models.CharField(choices=[("draft", "Brouillon"), ("published", "Publiée"), ("closed", "Clôturée")], default="draft", max_length=12)),
            ("published_at", models.DateTimeField(blank=True, null=True)), ("created_at", models.DateTimeField(auto_now_add=True)),
            ("owner", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="campaigns", to=settings.AUTH_USER_MODEL)),
            ("organization", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to="core.organization")),
            ("campaign_type", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="core.campaigntype")),
        ], options={"constraints": [
            models.CheckConstraint(condition=models.Q(goal__gt=0), name="positive_campaign_goal"),
            models.CheckConstraint(condition=~models.Q(status="published") | (models.Q(reception_phone__regex=r"^\+243[0-9]{9}$") & models.Q(published_at__isnull=False)), name="published_campaign_requires_phone"),
        ]}),
        migrations.CreateModel(name="Contributor", fields=[
            ("id", pk()), ("display_name", models.CharField(blank=True, max_length=120)), ("anonymous", models.BooleanField(default=True)),
            ("campaign", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="contributors", to="core.campaign")),
            ("user", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="Payment", fields=[
            ("id", pk()), ("reference", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
            ("amount", models.DecimalField(decimal_places=2, max_digits=14, validators=[django.core.validators.MinValueValidator(1)])),
            ("currency", models.CharField(choices=CURRENCIES, max_length=3)),
            ("provider_reference", models.CharField(blank=True, max_length=160, null=True, unique=True)),
            ("status", models.CharField(choices=[("pending", "En attente"), ("confirmed", "Confirmé"), ("failed", "Échoué"), ("refunded", "Remboursé")], default="pending", max_length=12)),
            ("created_at", models.DateTimeField(auto_now_add=True)), ("confirmed_at", models.DateTimeField(blank=True, null=True)),
            ("contributor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="payments", to="core.contributor")),
        ], options={"constraints": [models.CheckConstraint(condition=models.Q(amount__gt=0), name="positive_payment_amount")]}),
        migrations.CreateModel(name="Message", fields=[
            ("id", pk()), ("text", models.TextField(max_length=2000)), ("approved", models.BooleanField(default=False)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("campaign", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="messages", to="core.campaign")),
            ("author", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="Notification", fields=[
            ("id", pk()), ("text", models.CharField(max_length=255)),
            ("read_at", models.DateTimeField(blank=True, null=True)), ("created_at", models.DateTimeField(auto_now_add=True)),
            ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="notifications", to=settings.AUTH_USER_MODEL)),
        ]),
    ]
