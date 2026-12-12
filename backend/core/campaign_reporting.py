"""Protected campaign editorial updates and financial reporting (not settlement balances)."""
from decimal import Decimal
from django.db import transaction
from django.db.models import Count, F, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_POST
from rest_framework import serializers
from .account_views import auth_required, parse
from .organization_views import verified, not_found
from .campaign_permissions import can_edit, lock_campaign
from .campaign_manage import detail
from .campaign_audit import record
from .personal_views import page_result
from .models import Campaign, CampaignAudit, Payment, OrganizationMembership

class EditorialInput(serializers.Serializer):
    title=serializers.CharField(max_length=160)
    description=serializers.CharField(max_length=15000)

@never_cache
@csrf_protect
@require_POST
def editorial(request,pk):
    denied=auth_required(request)
    if denied is not None:
        return denied
    denied=verified(request)
    if denied is not None:
        return denied
    data,invalid=parse(request,EditorialInput,max_bytes=128*1024)
    if invalid is not None:
        return invalid
    with transaction.atomic():
        c=lock_campaign(pk)
        if not can_edit(c,request.user):
            return not_found()
        if c.status!=Campaign.Status.PUBLISHED:
            return JsonResponse({"detail":"Cagnotte publiée requise."},status=409)
        changed=[key for key,value in data.items() if getattr(c,key)!=value]
        for key in changed:
            setattr(c,key,data[key])
        if changed:
            c.save(update_fields=changed)
            record(c,request.user,"editorial_updated",changed)
        return JsonResponse(detail(c))

def authorized_campaign(request,pk):
    campaign=get_object_or_404(Campaign,pk=pk)
    return campaign if can_edit(campaign,request.user) else None

@never_cache
@require_GET
def audit(request,pk):
    denied=auth_required(request)
    if denied is not None:
        return denied
    campaign=authorized_campaign(request,pk)
    if not campaign:
        return not_found()
    qs=CampaignAudit.objects.filter(campaign=campaign).select_related("actor")
    return page_result(request,qs,lambda e:{"id":e.pk,"action":e.action,
        "actor":(e.actor.get_full_name() or "Membre") if e.actor else "Compte supprimé",
        "changed_fields":e.changed_fields,"created_at":e.created_at.isoformat()})

def report(campaigns):
    rows=[]
    for currency in ("USD","CDF"):
        scoped=campaigns.filter(currency=currency)
        payments=Payment.objects.filter(contributor__campaign__in=scoped,currency=F("contributor__campaign__currency"))
        groups={row["status"]:row for row in payments.values("status").annotate(total=Sum("amount"),count=Count("pk"))}
        statuses={status:{"amount":format(groups.get(status,{}).get("total") or Decimal("0"),".2f"),"count":groups.get(status,{}).get("count",0)} for status in Payment.Status.values}
        rows.append({"currency":currency,"campaign_count":scoped.count(),"statuses":statuses,
            "contributor_count":payments.filter(status=Payment.Status.CONFIRMED).values("contributor_id").distinct().count()})
    return rows

@never_cache
@require_GET
def statistics(request,pk):
    denied=auth_required(request)
    if denied is not None:
        return denied
    campaign=authorized_campaign(request,pk)
    if not campaign:
        return not_found()
    return JsonResponse({"currencies":report(Campaign.objects.filter(pk=pk))})

@never_cache
@require_GET
def organization_statistics(request,pk):
    denied=auth_required(request)
    if denied is not None:
        return denied
    if not OrganizationMembership.objects.filter(organization_id=pk,user=request.user).exists():
        return not_found()
    return JsonResponse({"currencies":report(Campaign.objects.filter(organization_id=pk).exclude(status=Campaign.Status.DISCARDED))})
