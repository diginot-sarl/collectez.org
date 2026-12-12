import re
import secrets
import core.contribution_codes
from django.db import migrations, models

def convert_codes(apps,schema_editor):
    Payment=apps.get_model("core","Payment")
    qs=Payment.objects.using(schema_editor.connection.alias)
    # Run without concurrent application writes. Preserve any already valid
    # ten-digit code, and replace only the previous development format.
    for pk,old in qs.values_list("pk","contribution_code").order_by("pk").iterator(chunk_size=500):
        if re.fullmatch(r"[1-9][0-9]{9}",old or ""):
            continue
        for _ in range(100):
            code=str(1_000_000_000+secrets.randbelow(9_000_000_000))
            if not qs.filter(contribution_code=code).exists():
                qs.filter(pk=pk).update(contribution_code=code)
                break
        else:
            raise RuntimeError("Unable to allocate contribution code")

class Migration(migrations.Migration):
    dependencies=[("core","0012_contribution_code")]
    operations=[
        migrations.RunPython(convert_codes,migrations.RunPython.noop),
        migrations.AlterField(model_name="payment",name="contribution_code",field=models.CharField(max_length=10,unique=True,editable=False,default=core.contribution_codes.generate_numeric_contribution_code)),
        migrations.AddConstraint(model_name="payment",constraint=models.CheckConstraint(condition=models.Q(contribution_code__regex=r"^[1-9][0-9]{9}$"),name="payment_code_ten_digits")),
    ]
