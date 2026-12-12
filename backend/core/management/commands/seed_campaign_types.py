from django.core.management.base import BaseCommand
from core.models import CampaignType

class Command(BaseCommand):
    help="Create initial campaign categories without overwriting existing ones."

    def handle(self,*args,**options):
        for slug,name in [("sante","Santé"),("education","Éducation"),("solidarite","Solidarité"),("urgence","Urgences"),("communaute","Projets communautaires"),("culture","Culture et sport"),("autres","Autres")]:
            CampaignType.objects.get_or_create(slug=slug,defaults={"name":name})
        self.stdout.write(self.style.SUCCESS("Catégories initiales disponibles."))
