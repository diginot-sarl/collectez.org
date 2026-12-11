from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("core", "0004_user_avatar_key")]
    operations = [
        migrations.AddField(model_name="organization",name="handle",
            field=models.SlugField(blank=True,max_length=60,null=True,unique=True)),
        migrations.AddField(model_name="organization",name="logo_key",
            field=models.CharField(blank=True,editable=False,max_length=255)),
    ]
