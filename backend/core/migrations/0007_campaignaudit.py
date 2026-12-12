import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("core", "0006_invitation_lifecycle")]
    operations = [
        migrations.CreateModel(name="CampaignAudit", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("action", models.CharField(max_length=40)),
            ("changed_fields", models.JSONField(blank=True, default=list)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("actor", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ("campaign", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="audit_events", to="core.campaign")),
        ], options={"ordering":["-created_at","-pk"]})
    ]
