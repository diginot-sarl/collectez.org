import django.db.models.deletion
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies=[("core","0009_payment_webhook")]
    operations=[
        migrations.AlterField(model_name="paymentintent",name="state",field=models.CharField(choices=[("creating","Création en cours"),("ready","Checkout disponible"),("uncertain","Rapprochement requis"),("rejected","Création refusée"),("succeeded","Paiement de test confirmé"),("failed","Échec vérifié"),("cancelled","Annulation vérifiée"),("expired","Expiration vérifiée")],default="creating",max_length=12)),
        migrations.AddField(model_name="paymentintent",name="last_checked_at",field=models.DateTimeField(blank=True,null=True)),
        migrations.AddField(model_name="paymentintent",name="cancellation_requested_at",field=models.DateTimeField(blank=True,null=True)),
        migrations.AddField(model_name="paymentintent",name="provider_status",field=models.CharField(blank=True,editable=False,max_length=40)),
        migrations.CreateModel(name="PaymentReconciliation",fields=[
            ("id",models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name="ID")),
            ("action",models.CharField(max_length=16)),
            ("outcome",models.CharField(max_length=40)),
            ("created_at",models.DateTimeField(auto_now_add=True)),
            ("intent",models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name="reconciliations",to="core.paymentintent")),
        ]),
    ]
