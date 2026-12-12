from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models import Max
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Campaign, CampaignMedia, OrganizationMembership
from .image_processing import optimize_image
from .campaign_permissions import can_edit, lock_campaign
from .campaign_audit import record
from .campaign_updates import remove_keys

MAX_GALLERY = 12

def describe_media(media):
    return {"id": str(media.pk), "caption": media.caption, "position": media.position,
        "variants": [{"width": v["width"], "height": v["height"], "size": v["size"],
            "url": f"/api/v1/media/{media.pk}/{v['width']}"} for v in media.variants]}

class UploadSerializer(serializers.Serializer):
    image = serializers.FileField(allow_empty_file=False)
    caption = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")

class GalleryManage(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request, pk):
        campaign = get_object_or_404(Campaign, pk=pk)
        if not can_edit(campaign, request.user):
            raise Http404
        return Response([describe_media(item) for item in campaign.media.all()])

    def post(self, request, pk):
        campaign = get_object_or_404(Campaign, pk=pk)
        if not can_edit(campaign, request.user):
            raise Http404
        if campaign.status != Campaign.Status.DRAFT:
            return Response({"detail": "La galerie est modifiable en brouillon pour cette tranche."}, status=409)
        serializer = UploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            variants = optimize_image(serializer.validated_data["image"])
        except ValidationError as exc:
            return Response({"image": exc.messages}, status=400)
        saved = []
        try:
            with transaction.atomic():
                campaign = lock_campaign(pk)
                if not can_edit(campaign, request.user):
                    raise Http404
                if campaign.status != Campaign.Status.DRAFT or campaign.media.count() >= MAX_GALLERY:
                    return Response({"detail": "Brouillon requis ; 12 photos au maximum."}, status=409)
                last = campaign.media.aggregate(last=Max("position"))["last"]
                media = CampaignMedia(campaign=campaign, caption=serializer.validated_data["caption"],
                    position=0 if last is None else last+1)
                records = []
                for variant in variants:
                    key = default_storage.save(f"campaigns/{media.pk}/{variant['width']}.webp", ContentFile(variant["data"]))
                    saved.append(key)
                    records.append({k: v for k,v in variant.items() if k != "data"} | {"key": key})
                media.variants = records
                media.save(force_insert=True)
                record(campaign,request.user,"photo_added",["gallery"])
        except Exception:
            for key in saved:
                default_storage.delete(key)
            raise
        return Response(describe_media(media), status=status.HTTP_201_CREATED)

class GalleryItem(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, pk, media_id):
        campaign=get_object_or_404(Campaign,pk=pk)
        if not can_edit(campaign,request.user):
            raise Http404
        if not request.user.email_verified_at:
            return Response({"detail":"Email vérifié requis."},status=403)
        if campaign.status!=Campaign.Status.DRAFT:
            return Response({"detail":"Brouillon requis."},status=409)
        get_object_or_404(campaign.media,pk=media_id)
        serializer=UploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            variants=optimize_image(serializer.validated_data["image"])
        except ValidationError as exc:
            return Response({"image":exc.messages},status=400)
        saved=[]
        try:
            with transaction.atomic():
                campaign=lock_campaign(pk)
                if not can_edit(campaign,request.user):
                    raise Http404
                if campaign.status!=Campaign.Status.DRAFT:
                    return Response({"detail":"Brouillon requis."},status=409)
                old=get_object_or_404(campaign.media,pk=media_id)
                replacement=CampaignMedia(campaign=campaign,position=old.position,caption=serializer.validated_data["caption"])
                records=[]
                for variant in variants:
                    key=default_storage.save(f"campaigns/{replacement.pk}/{variant['width']}.webp",ContentFile(variant["data"]))
                    saved.append(key)
                    records.append({k:v for k,v in variant.items() if k!="data"}|{"key":key})
                keys=[v["key"] for v in old.variants]
                replacement.variants=records
                old.delete()
                replacement.save(force_insert=True)
                record(campaign,request.user,"photo_replaced",["gallery"])
                transaction.on_commit(lambda:remove_keys(keys),robust=True)
        except Exception:
            remove_keys(saved)
            raise
        return Response(describe_media(replacement))

    @transaction.atomic
    def delete(self, request, pk, media_id):
        campaign = lock_campaign(pk)
        if not can_edit(campaign, request.user):
            raise Http404
        if campaign.status != Campaign.Status.DRAFT:
            return Response({"detail": "Brouillon requis."}, status=409)
        item = get_object_or_404(campaign.media, pk=media_id)
        keys = [v["key"] for v in item.variants]
        item.delete()
        record(campaign,request.user,"photo_removed",["gallery"])
        def cleanup():
            for key in keys:
                default_storage.delete(key)
        transaction.on_commit(cleanup, robust=True)
        return Response(status=204)

class MediaFile(APIView):
    permission_classes = [AllowAny]

    def get(self, request, media_id, width):
        media = get_object_or_404(CampaignMedia.objects.select_related("campaign"), pk=media_id)
        public = media.campaign.status == Campaign.Status.PUBLISHED
        if not public and not can_edit(media.campaign, request.user):
            raise Http404
        variant = next((v for v in media.variants if v["width"] == width), None)
        if not variant:
            raise Http404
        try:
            stream = default_storage.open(variant["key"], "rb")
        except FileNotFoundError:
            raise Http404
        response = FileResponse(stream, content_type="image/webp")
        response["Cache-Control"] = "private, no-store" if not public else "public, max-age=60, must-revalidate"
        response["X-Content-Type-Options"] = "nosniff"
        return response
