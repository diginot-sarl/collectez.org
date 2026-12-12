"""Campaign draft lifecycle. Payment activation is deliberately not part of publication."""
import uuid
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils.text import slugify
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods, require_POST, require_GET
from rest_framework import serializers
from .account_views import auth_required, parse, rate_limit
from .organization_views import verified, forbidden, not_found
from .personal_views import page_result
from .campaign_permissions import can_edit, lock_campaign, EDIT_ROLES
from .media_views import describe_media
from .models import Campaign, CampaignType, Organization, OrganizationMembership, phone_validator
from .services import publish_campaign
from .campaign_audit import record
from .notification_service import campaign_event
from .campaign_updates import remove_keys

class DraftInput(serializers.Serializer):
    title=serializers.CharField(max_length=160)
    description=serializers.CharField(max_length=15000)
    category=serializers.SlugField(max_length=50)
    goal=serializers.DecimalField(max_digits=14,decimal_places=2,min_value=1)
    currency=serializers.ChoiceField(choices=Campaign.Currency.choices)
    reception_phone=serializers.CharField(max_length=13,allow_blank=True,required=False,default="",validators=[phone_validator])

class CreateInput(DraftInput):
    organization_id=serializers.IntegerField(min_value=1,max_value=2**63-1,required=False,allow_null=True,default=None)

class GalleryOrder(serializers.Serializer):
    ids=serializers.ListField(child=serializers.UUIDField(),min_length=1,max_length=12)

def error(message,status=400):
    return JsonResponse({"detail":message},status=status)

def summary(c,editable=True):
    return {"id":c.pk,"title":c.title,"slug":c.slug,"status":c.status,"goal":str(c.goal),"currency":c.currency,"created_at":c.created_at.isoformat(),"can_edit":editable}

def detail(c):
    return {**summary(c),"description":c.description,"category":c.campaign_type.slug,
        "category_name":c.campaign_type.name,"organization_id":c.organization_id,
        "reception_phone":c.reception_phone,"gallery":[describe_media(m) for m in c.media.all()]}

def check_write(request):
    denied=auth_required(request)
    return denied if denied is not None else verified(request)

def set_fields(c,data):
    category=CampaignType.objects.filter(slug=data["category"],active=True).first()
    if not category:
        return error("Sélectionnez une catégorie active.")
    c.campaign_type=category
    for key in ("title","description","goal","currency","reception_phone"):
        setattr(c,key,data[key])
    return None

@never_cache
@csrf_protect
@require_http_methods(["POST"])
def create(request):
    denied=check_write(request)
    if denied is not None:
        return denied
    blocked=rate_limit(request,"campaign-create",15)
    if blocked is not None:
        return blocked
    data,invalid=parse(request,CreateInput,max_bytes=128*1024)
    if invalid is not None:
        return invalid
    with transaction.atomic():
        org_id=data["organization_id"]
        if org_id:
            org=get_object_or_404(Organization.objects.select_for_update(),pk=org_id)
            if not OrganizationMembership.objects.filter(organization=org,user=request.user,role__in=EDIT_ROLES).exists():
                return not_found()
        c=Campaign(owner=request.user,organization_id=org_id,slug=(slugify(data["title"])[:145] or "cagnotte")+"-"+uuid.uuid4().hex)
        invalid=set_fields(c,data)
        if invalid is not None:
            return invalid
        c.save()
        record(c,request.user,"created")
        return JsonResponse(detail(c),status=201)

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def manage(request,pk):
    denied=auth_required(request)
    if denied is not None:
        return denied
    if request.method=="GET":
        c=get_object_or_404(Campaign.objects.select_related("campaign_type"),pk=pk)
        if not can_edit(c,request.user):
            return not_found()
        return JsonResponse(detail(c))
    denied=verified(request)
    if denied is not None:
        return denied
    data,invalid=parse(request,DraftInput,max_bytes=128*1024)
    if invalid is not None:
        return invalid
    with transaction.atomic():
        c=lock_campaign(pk)
        if not can_edit(c,request.user):
            return not_found()
        if c.status!=Campaign.Status.DRAFT:
            return error("Seuls les brouillons sont modifiables pour le moment.",409)
        before={key:getattr(c,key) for key in ("title","description","goal","currency","reception_phone","campaign_type_id")}
        invalid=set_fields(c,data)
        if invalid is not None:
            return invalid
        c.save(update_fields=["title","description","goal","currency","reception_phone","campaign_type"])
        changed=[key for key,value in before.items() if getattr(c,key)!=value]
        if changed:
            record(c,request.user,"draft_updated",changed)
        return JsonResponse(detail(c))

@never_cache
@csrf_protect
@require_POST
def transition(request,pk,action):
    denied=check_write(request)
    if denied is not None:
        return denied
    with transaction.atomic():
        c=lock_campaign(pk)
        if not can_edit(c,request.user):
            return not_found()
        if action=="publish":
            if not c.campaign_type.active:
                return error("Sélectionnez une catégorie active.")
            try:
                c=publish_campaign(pk,request.user)
            except ValidationError as exc:
                return error(" ".join(exc.messages))
            except PermissionDenied:
                return forbidden()
        elif action=="close":
            if c.status!=Campaign.Status.PUBLISHED:
                return error("Seule une cagnotte publiée peut être clôturée.",409)
            c.status=Campaign.Status.CLOSED
            c.save(update_fields=["status"])
        else:
            return not_found()
        record(c,request.user,"published" if action=="publish" else "closed",["status"])
        campaign_event(c,f"campaign:{c.pk}:{action}","Cagnotte publiée" if action=="publish" else "Cagnotte clôturée")
        return JsonResponse(detail(c))

@never_cache
@csrf_protect
@require_POST
def reorder(request,pk):
    denied=check_write(request)
    if denied is not None:
        return denied
    data,invalid=parse(request,GalleryOrder)
    if invalid is not None:
        return invalid
    with transaction.atomic():
        c=lock_campaign(pk)
        if not can_edit(c,request.user):
            return not_found()
        if c.status!=Campaign.Status.DRAFT:
            return error("Brouillon requis.",409)
        rows={m.pk:m for m in c.media.all()}
        ids=data["ids"]
        if len(ids)!=len(rows) or set(ids)!=set(rows):
            return error("La liste doit contenir chaque photo exactement une fois.")
        # Move to unused temporary positions before assigning final positions.
        used={m.position for m in rows.values()}|set(range(len(ids)))
        temp=(i for i in range(32767,-1,-1) if i not in used)
        for key in ids:
            row=rows[key]
            row.position=next(temp)
            row.save(update_fields=["position"])
        for position,key in enumerate(ids):
            row=rows[key]
            row.position=position
            row.save(update_fields=["position"])
        record(c,request.user,"gallery_reordered",["gallery"])
        return JsonResponse(detail(c))

@never_cache
@require_GET
def organization_campaigns(request,pk):
    denied=auth_required(request)
    if denied is not None:
        return denied
    member=OrganizationMembership.objects.filter(organization_id=pk,user=request.user).first()
    if not member:
        return not_found()
    qs=Campaign.objects.filter(organization_id=pk).exclude(status=Campaign.Status.DISCARDED).order_by("-created_at","-pk")
    return page_result(request,qs,lambda c:summary(c,member.role in EDIT_ROLES))

@never_cache
@csrf_protect
@require_POST
def discard(request,pk):
    denied=check_write(request)
    if denied is not None:
        return denied
    with transaction.atomic():
        c=lock_campaign(pk)
        if not can_edit(c,request.user):
            return not_found()
        if c.status!=Campaign.Status.DRAFT or c.published_at or c.contributors.exists() or c.payment_intents.exists() or c.updates.exists() or c.messages.exists():
            return error("Seul un brouillon jamais publié et sans activité peut être supprimé.",409)
        keys=[v["key"] for m in c.media.all() for v in m.variants]
        c.media.all().delete()
        c.status=Campaign.Status.DISCARDED
        c.cover_url=""
        c.reception_phone=""
        c.save(update_fields=["status","cover_url","reception_phone"])
        record(c,request.user,"draft_discarded",["status","gallery","reception_phone"])
        transaction.on_commit(lambda:remove_keys(keys),robust=True)
    return JsonResponse({"discarded":True})
