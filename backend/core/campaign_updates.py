"""Published campaign updates. Photos stay behind authorized media routes."""
import logging
import uuid
from urllib.parse import urlsplit
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import transaction
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_http_methods
from rest_framework import serializers
from .account_views import auth_required, rate_limit
from .organization_views import verified, not_found
from .campaign_permissions import can_edit, lock_campaign
from .campaign_audit import record
from .personal_views import page_result
from .image_processing import optimize_image
from .models import Campaign, CampaignUpdate

logger=logging.getLogger(__name__)
VIDEO_HOSTS={"youtube.com","www.youtube.com","youtu.be","vimeo.com","www.vimeo.com"}
MAX_UPDATES=100

class UpdateInput(serializers.Serializer):
    title=serializers.CharField(max_length=160)
    text=serializers.CharField(max_length=6000)
    video_url=serializers.URLField(max_length=500,allow_blank=True,required=False,default="")
    remove_image=serializers.BooleanField(required=False,default=False)

    def validate_video_url(self,value):
        if not value:
            return value
        try:
            u=urlsplit(value)
            if u.scheme!="https" or u.hostname not in VIDEO_HOSTS or u.username or u.password or u.port not in (None,443):
                raise ValueError
        except ValueError:
            raise serializers.ValidationError("Lien HTTPS YouTube ou Vimeo requis.")
        return value

def describe(row,private=False):
    data={"id":str(row.pk),"title":row.title,"text":row.text,"video_url":row.video_url,
        "created_at":row.created_at.isoformat(),"updated_at":row.updated_at.isoformat(),
        "variants":[{"width":v["width"],"height":v["height"],"size":v["size"],
            "url":f"/api/v1/update-media/{row.pk}/{v['version']}/{v['width']}"} for v in row.variants]}
    if private:
        data["visible"]=row.visible
    return data

def remove_keys(keys):
    for key in keys:
        try:
            default_storage.delete(key)
        except Exception:
            logger.warning("Campaign update media cleanup failed")

@never_cache
@require_GET
def public_updates(request,slug):
    c=get_object_or_404(Campaign,slug=slug,status=Campaign.Status.PUBLISHED)
    return page_result(request,c.updates.filter(visible=True),describe)

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def updates(request,pk):
    denied=auth_required(request)
    if denied is not None:
        return denied
    c=get_object_or_404(Campaign,pk=pk)
    if not can_edit(c,request.user):
        return not_found()
    if request.method=="GET":
        return page_result(request,c.updates.all(),lambda r:describe(r,True))
    return save_update(request,c)

@never_cache
@csrf_protect
@require_http_methods(["POST","DELETE"])
def update_item(request,pk,update_id):
    denied=auth_required(request)
    if denied is not None:
        return denied
    c=get_object_or_404(Campaign,pk=pk)
    if not can_edit(c,request.user):
        return not_found()
    if request.method=="POST":
        return save_update(request,c,update_id)
    denied=verified(request)
    if denied is not None:
        return denied
    with transaction.atomic():
        c=lock_campaign(pk)
        if not can_edit(c,request.user):
            return not_found()
        row=get_object_or_404(c.updates,pk=update_id)
        if row.visible:
            old=[v["key"] for v in row.variants]
            row.visible=False
            row.variants=[]
            row.save(update_fields=["visible","variants","updated_at"])
            record(c,request.user,"update_hidden",["updates"])
            transaction.on_commit(lambda:remove_keys(old),robust=True)
    return JsonResponse({"hidden":True})

def save_update(request,c,update_id=None):
    denied=verified(request)
    if denied is not None:
        return denied
    if c.status!=Campaign.Status.PUBLISHED:
        return JsonResponse({"detail":"Cagnotte publiée requise."},status=409)
    blocked=rate_limit(request,"campaign-update",20)
    if blocked is not None:
        return blocked
    if request.content_type!="multipart/form-data":
        return JsonResponse({"detail":"Formulaire multipart requis."},status=415)
    serializer=UpdateInput(data=request.POST)
    if not serializer.is_valid():
        return JsonResponse({"errors":serializer.errors},status=400)
    data=serializer.validated_data
    files=request.FILES.getlist("image")
    if len(files)>1 or (files and data["remove_image"]):
        return JsonResponse({"detail":"Une seule photo, ajout ou retrait."},status=400)
    try:
        variants=optimize_image(files[0],widths=(320,640,1280),targets=(80*1024,150*1024,250*1024)) if files else []
    except ValidationError as exc:
        return JsonResponse({"detail":" ".join(exc.messages)},status=400)
    saved=[]
    try:
        with transaction.atomic():
            c=lock_campaign(c.pk)
            if not can_edit(c,request.user):
                return not_found()
            if c.status!=Campaign.Status.PUBLISHED:
                return JsonResponse({"detail":"Cagnotte publiée requise."},status=409)
            if update_id:
                row=get_object_or_404(c.updates,pk=update_id,visible=True)
            else:
                if c.updates.count()>=MAX_UPDATES:
                    return JsonResponse({"detail":"Limite de 100 actualités atteinte."},status=409)
                row=CampaignUpdate(campaign=c,author=request.user)
            old=[v["key"] for v in row.variants]
            row.title=data["title"]
            row.text=data["text"]
            row.video_url=data["video_url"]
            if variants:
                version=uuid.uuid4().hex
                records=[]
                for variant in variants:
                    key=default_storage.save(f"updates/{row.pk}/{version}/{variant['width']}.webp",ContentFile(variant["data"]))
                    saved.append(key)
                    records.append({k:v for k,v in variant.items() if k!="data"}|{"key":key,"version":version})
                row.variants=records
            elif data["remove_image"]:
                row.variants=[]
            row.save()
            record(c,request.user,"update_edited" if update_id else "update_published",["updates"])
            if variants or data["remove_image"]:
                transaction.on_commit(lambda:remove_keys(old),robust=True)
    except Exception:
        remove_keys(saved)
        raise
    return JsonResponse(describe(row,True),status=200 if update_id else 201)

@require_GET
def update_media(request,update_id,version,width):
    row=get_object_or_404(CampaignUpdate.objects.select_related("campaign"),pk=update_id,visible=True)
    public=row.campaign.status==Campaign.Status.PUBLISHED
    if not public and not can_edit(row.campaign,request.user):
        raise Http404
    variant=next((v for v in row.variants if v["width"]==width and v["version"]==version),None)
    if not variant:
        raise Http404
    try:
        stream=default_storage.open(variant["key"],"rb")
    except FileNotFoundError:
        raise Http404
    response=FileResponse(stream,content_type="image/webp")
    response["Cache-Control"]="public, max-age=60, must-revalidate" if public else "private, no-store"
    response["X-Content-Type-Options"]="nosniff"
    return response
