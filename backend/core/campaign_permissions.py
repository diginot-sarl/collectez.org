from django.http import Http404
from django.shortcuts import get_object_or_404
from .models import Campaign, Organization, OrganizationMembership

EDIT_ROLES={"owner","admin","editor"}

def can_edit(campaign,user):
    if campaign.status==Campaign.Status.DISCARDED or not user.is_authenticated or not user.is_active:
        return False
    if campaign.organization_id:
        return OrganizationMembership.objects.filter(organization_id=campaign.organization_id,user=user,role__in=EDIT_ROLES).exists()
    return campaign.owner_id==user.pk

def lock_campaign(pk):
    """Must run in atomic; lock organization before campaign, matching member revocation."""
    base=get_object_or_404(Campaign,pk=pk)
    if base.organization_id:
        get_object_or_404(Organization.objects.select_for_update(),pk=base.organization_id)
    return get_object_or_404(Campaign.objects.select_for_update(),pk=pk)
