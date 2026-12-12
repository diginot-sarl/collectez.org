import uuid
import django.db.models.deletion
import django.core.validators
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("core", "0007_campaignaudit")]
    operations = [
        migrations.CreateModel(name="PaymentIntent", fields=[
            ("id", models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("reference", models.UUIDField(default=uuid.uuid4,editable=False,unique=True)),
            ("idempotency_key", models.UUIDField(editable=False,unique=True)),
            ("scope", models.CharField(editable=False,max_length=80)),
            ("amount", models.DecimalField(decimal_places=2,max_digits=14,validators=[django.core.validators.MinValueValidator(1)])),
            ("currency", models.CharField(choices=[("CDF","Franc congolais"),("USD","Dollar américain")],max_length=3)),
            ("intended_reception_phone", models.CharField(editable=False,max_length=13)),
            ("environment", models.CharField(default="uat",editable=False,max_length=12)),
            ("state", models.CharField(choices=[("creating","Création en cours"),("ready","Checkout disponible"),("uncertain","Rapprochement requis"),("rejected","Création refusée")],default="creating",max_length=12)),
            ("provider_intent_id", models.CharField(blank=True,editable=False,max_length=160,null=True,unique=True)),
            ("checkout_url", models.TextField(blank=True,editable=False)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("updated_at", models.DateTimeField(auto_now=True)),
            ("campaign", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="payment_intents",to="core.campaign")),
            ("user", models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to=settings.AUTH_USER_MODEL)),
        ],options={"constraints":[
            models.CheckConstraint(condition=models.Q(amount__gte=1),name="intent_minimum_amount"),
            models.CheckConstraint(condition=models.Q(environment="uat"),name="intent_uat_only"),
            models.UniqueConstraint(fields=("scope","campaign"),condition=models.Q(state__in=["creating","ready","uncertain"]),name="one_open_intent_per_scope_campaign"),
        ]})
    ]
