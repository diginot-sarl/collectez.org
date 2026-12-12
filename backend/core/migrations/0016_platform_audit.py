import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies=[("core","0015_campaign_discarded")]
    operations=[
        migrations.AddField(model_name="user",name="session_version",field=models.PositiveBigIntegerField(default=0,editable=False)),
        migrations.CreateModel(name="PlatformAudit",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("action",models.CharField(max_length=60)),
            ("target_type",models.CharField(max_length=40)),
            ("target_id",models.CharField(max_length=80)),
            ("reason",models.CharField(max_length=500)),
            ("created_at",models.DateTimeField(auto_now_add=True)),
            ("actor",models.ForeignKey(null=True,on_delete=django.db.models.deletion.SET_NULL,related_name="platform_audits",to=settings.AUTH_USER_MODEL)),
        ],options={"ordering":["-created_at","-pk"]}),
    ]
