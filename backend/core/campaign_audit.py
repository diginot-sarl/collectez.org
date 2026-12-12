from .models import CampaignAudit

def record(campaign, actor, action, changed_fields=()):
    # Store field names, not raw phone numbers, descriptions, tokens or payment data.
    return CampaignAudit.objects.create(campaign=campaign,actor=actor,action=action,changed_fields=sorted(set(changed_fields)))
