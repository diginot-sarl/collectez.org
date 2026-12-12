from django.db import migrations,models
class Migration(migrations.Migration):
    dependencies=[("core","0014_campaignupdate")]
    operations=[migrations.AlterField(model_name="campaign",name="status",field=models.CharField(choices=[("draft","Brouillon"),("published","Publiée"),("closed","Clôturée"),("discarded","Brouillon supprimé")],default="draft",max_length=12))]
