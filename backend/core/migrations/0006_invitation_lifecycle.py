import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies=[("core","0005_organization_handle_logo_key")]
    operations=[
        migrations.AddField(model_name="organizationinvitation",name="revoked_at",field=models.DateTimeField(blank=True,null=True)),
        migrations.AddField(model_name="organizationinvitation",name="created_at",field=models.DateTimeField(auto_now_add=True,null=True)),
        migrations.AddField(model_name="organizationinvitation",name="invited_by",field=models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,related_name="organization_invitations_sent",to=settings.AUTH_USER_MODEL)),
    ]
