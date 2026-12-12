import django.db.models.deletion
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies=[("core","0010_payment_reconciliation")]
    operations=[
        migrations.AddField(model_name="payment",name="public_name",field=models.CharField(blank=True,default="",max_length=120)),
        migrations.AddField(model_name="payment",name="hide_amount",field=models.BooleanField(default=True)),
        migrations.AddField(model_name="message",name="payment",field=models.OneToOneField(blank=True,null=True,on_delete=django.db.models.deletion.PROTECT,related_name="support_message",to="core.payment")),
    ]
