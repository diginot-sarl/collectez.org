from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone
from .models import Campaign, OrganizationMembership, phone_validator
from .campaign_permissions import lock_campaign

@transaction.atomic
def publish_campaign(campaign_id, actor):
    if not actor.is_authenticated or not actor.is_active:
        raise PermissionDenied
    campaign = lock_campaign(campaign_id)
    if campaign.organization_id:
        allowed = OrganizationMembership.objects.filter(organization_id=campaign.organization_id, user=actor,
            role__in=["owner", "admin", "editor"]).exists()
    else:
        allowed = campaign.owner_id == actor.pk
    if not allowed:
        raise PermissionDenied
    if campaign.status != Campaign.Status.DRAFT:
        raise ValidationError("Seul un brouillon peut être publié.")
    phone_validator(campaign.reception_phone)
    campaign.status = Campaign.Status.PUBLISHED
    campaign.published_at = timezone.now()
    campaign.full_clean()
    campaign.save(update_fields=["status", "published_at"])
    return campaign
