import secrets
import core.contribution_codes
from django.db import migrations, models

def backfill(apps,schema_editor):
    Payment=apps.get_model("core","Payment")
    qs=Payment.objects.using(schema_editor.connection.alias)
    alphabet="0123456789ABCDEFGHJKMNPQRSTVWXYZ"
    # Generate one code for each existing row. The temporary unique column
    # also prevents duplicates during this data migration.
    for pk in qs.filter(contribution_code__isnull=True).values_list("pk",flat=True).iterator(chunk_size=500):
        while True:
            chars="".join(secrets.choice(alphabet) for _ in range(12))
            code="CLT-"+"-".join(chars[i:i+4] for i in range(0,12,4))
            if not qs.filter(contribution_code=code).exists():
                qs.filter(pk=pk,contribution_code__isnull=True).update(contribution_code=code)
                break

class Migration(migrations.Migration):
    dependencies=[("core","0011_contribution_privacy_message")]
    operations=[
        migrations.AddField(model_name="payment",name="contribution_code",field=models.CharField(max_length=18,unique=True,editable=False,null=True)),
        migrations.RunPython(backfill,migrations.RunPython.noop),
        migrations.AlterField(model_name="payment",name="contribution_code",field=models.CharField(max_length=18,unique=True,editable=False,default=core.contribution_codes.generate_contribution_code)),
    ]
