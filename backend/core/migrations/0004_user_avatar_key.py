from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("core", "0003_user_email_verified_at")]
    operations = [
        migrations.AddField(model_name="user", name="avatar_key",
            field=models.CharField(blank=True, editable=False, max_length=255))
    ]
