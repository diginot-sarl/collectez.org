"""Only for a fresh disposable SQLite E2E database. Never run on staging."""
import os
from django.conf import settings
from django.utils import timezone
from core.models import User, CampaignType, Campaign, Contributor, Payment

if os.getenv("COLLECTEZ_E2E")!="1" or not settings.DEBUG or settings.DATABASES["default"]["ENGINE"]!="django.db.backends.sqlite3":
    raise RuntimeError("Disposable local E2E only")
if User.objects.exists() or Campaign.objects.exists() or Payment.objects.exists():
    raise RuntimeError("E2E requires a fresh database")
password="E2e-only-Password-2026!"
owner=User.objects.create_user("owner@example.test",password,first_name="Organisateur",email_verified_at=timezone.now())
donor=User.objects.create_user("donor@example.test",password,first_name="Donateur",email_verified_at=timezone.now())
User.objects.create_superuser("admin@example.test",password,first_name="Admin",email_verified_at=timezone.now())
category=CampaignType.objects.create(name="Solidarité E2E",slug="solidarite-e2e")
campaign=Campaign.objects.create(owner=owner,campaign_type=category,title="Cagnotte de recette E2E",slug="recette-e2e",description="Données fictives de recette locale.",goal=100,currency="USD",status="published",published_at=timezone.now(),reception_phone="+243810000000")
Payment.objects.create(contributor=Contributor.objects.create(campaign=campaign,user=donor),amount=25,currency="USD",status="confirmed",confirmed_at=timezone.now(),contribution_code="5837291046")
print("Disposable E2E fixtures created. No external payments.")
