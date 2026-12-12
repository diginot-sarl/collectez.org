import uuid
import django.db.models.deletion
from django.conf import settings
from django.db import migrations,models
class Migration(migrations.Migration):
    dependencies=[("core","0017_campaign_suspended")]
    operations=[
        migrations.AddField(model_name="notification",name="event_key",field=models.CharField(blank=True,max_length=180,null=True)),
        migrations.AddField(model_name="notification",name="email_state",field=models.CharField(default="none",max_length=12)),
        migrations.AddField(model_name="notification",name="email_updated_at",field=models.DateTimeField(blank=True,null=True)),
        migrations.AddConstraint(model_name="notification",constraint=models.UniqueConstraint(fields=("user","event_key"),name="unique_notification_event")),
        migrations.CreateModel(name="SupportCase",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("reference",models.UUIDField(default=uuid.uuid4,editable=False,unique=True)),
            ("kind",models.CharField(choices=[("report","Signalement"),("refund","Demande de remboursement"),("dispute","Litige")],max_length=12)),
            ("state",models.CharField(choices=[("open","Nouveau"),("review","En cours"),("closed","Clôturé")],default="open",max_length=12)),
            ("description",models.TextField(max_length=2000)),
            ("resolution",models.CharField(blank=True,max_length=500)),
            ("created_at",models.DateTimeField(auto_now_add=True)),
            ("updated_at",models.DateTimeField(auto_now=True)),
            ("requester",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="support_cases",to=settings.AUTH_USER_MODEL)),
            ("campaign",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="support_cases",to="core.campaign")),
            ("payment",models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.PROTECT,related_name="support_cases",to="core.payment")),
        ],options={"constraints":[
            models.CheckConstraint(condition=models.Q(models.Q(kind="report",payment__isnull=True),models.Q(kind__in=["refund","dispute"],payment__isnull=False),_connector="OR"),name="support_case_payment_kind"),
            models.UniqueConstraint(fields=("requester","campaign","kind"),condition=models.Q(kind="report",state__in=["open","review"]),name="one_open_campaign_report"),
            models.UniqueConstraint(fields=("payment","kind"),condition=models.Q(payment__isnull=False,state__in=["open","review"]),name="one_open_payment_case"),
        ]}),
    ]
