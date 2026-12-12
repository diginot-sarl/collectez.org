import uuid
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies=[("core","0013_numeric_contribution_code")]
    operations=[
        migrations.CreateModel(name="CampaignUpdate",fields=[
            ("id",models.UUIDField(default=uuid.uuid4,editable=False,primary_key=True,serialize=False)),
            ("title",models.CharField(max_length=160)),
            ("text",models.TextField(max_length=6000)),
            ("video_url",models.URLField(blank=True,max_length=500)),
            ("variants",models.JSONField(default=list,editable=False)),
            ("visible",models.BooleanField(default=True)),
            ("created_at",models.DateTimeField(auto_now_add=True)),
            ("updated_at",models.DateTimeField(auto_now=True)),
            ("author",models.ForeignKey(null=True,on_delete=django.db.models.deletion.SET_NULL,to=settings.AUTH_USER_MODEL)),
            ("campaign",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="updates",to="core.campaign")),
        ],options={"ordering":["-created_at","-pk"]})
    ]
