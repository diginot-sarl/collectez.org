import django.db.models.deletion
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies=[("core","0008_paymentintent")]
    operations=[
        migrations.AlterField(model_name="paymentintent",name="state",field=models.CharField(choices=[("creating","Création en cours"),("ready","Checkout disponible"),("uncertain","Rapprochement requis"),("rejected","Création refusée"),("succeeded","Paiement de test confirmé")],default="creating",max_length=12)),
        migrations.AddField(model_name="paymentintent",name="provider_transaction_id",field=models.CharField(blank=True,editable=False,max_length=160,null=True,unique=True)),
        migrations.AddField(model_name="paymentintent",name="provider_payment_id",field=models.CharField(blank=True,editable=False,max_length=160,null=True,unique=True)),
        migrations.AddField(model_name="paymentintent",name="confirmed_at",field=models.DateTimeField(blank=True,null=True)),
        migrations.CreateModel(name="PaymentWebhookEvent",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("body_digest",models.CharField(editable=False,max_length=64,unique=True)),
            ("provider_status",models.CharField(max_length=40)),
            ("received_at",models.DateTimeField(auto_now_add=True)),
            ("intent",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="webhook_events",to="core.paymentintent")),
        ]),
    ]
