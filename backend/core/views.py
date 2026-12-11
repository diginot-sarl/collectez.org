from decimal import Decimal
from django.db.models import Sum, Q, Value, DecimalField, F, Count
from django.db.models.functions import Coalesce
from rest_framework import generics, serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .models import Campaign, CampaignType, Payment
from .media_views import describe_media

class PublicCampaignSerializer(serializers.ModelSerializer):
    collected = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    contributor_count = serializers.IntegerField(read_only=True)
    gallery = serializers.SerializerMethodField()
    def get_gallery(self, obj):
        return [describe_media(media) for media in obj.media.all()]
    category = serializers.CharField(source="campaign_type.name")
    organization = serializers.CharField(source="organization.name", allow_null=True)
    organization_handle = serializers.CharField(source="organization.handle", allow_null=True)
    class Meta:
        model = Campaign
        fields = ("slug", "title", "description", "goal", "collected", "contributor_count", "currency", "cover_url", "category", "organization", "organization_handle", "published_at", "gallery")

def public_campaigns():
    return Campaign.objects.filter(status=Campaign.Status.PUBLISHED).select_related("campaign_type", "organization").annotate(
        collected=Coalesce(Sum("contributors__payments__amount", filter=Q(contributors__payments__status=Payment.Status.CONFIRMED,
            contributors__payments__currency=F("currency"))), Value(Decimal("0")), output_field=DecimalField(max_digits=14, decimal_places=2)),
        contributor_count=Count("contributors", distinct=True, filter=Q(contributors__payments__status=Payment.Status.CONFIRMED, contributors__payments__currency=F("currency")))
    ).prefetch_related("media").order_by("-published_at", "-pk")


class CampaignList(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = PublicCampaignSerializer
    def get_queryset(self):
        qs = public_campaigns()
        params = self.request.query_params
        search = params.get("q", "").strip()[:150]
        category = params.get("category", "").strip()[:50]
        if search:
            qs = qs.filter(Q(title__icontains=search) | Q(description__icontains=search) | Q(organization__name__icontains=search))
        if category:
            qs = qs.filter(campaign_type__slug=category)
        organization = params.get("organization", "").strip()[:60]
        if organization:
            qs = qs.filter(organization__handle=organization)
        # Never rank raw USD and CDF amounts against one another.
        if params.get("sort") == "popular":
            return qs.order_by("-contributor_count", "-published_at", "-pk")
        if params.get("sort") == "oldest":
            return qs.order_by("published_at", "pk")
        return qs

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = CampaignType
        fields = ("slug", "name")

class CategoryList(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = CategorySerializer
    pagination_class = None

    def get_queryset(self):
        return CampaignType.objects.filter(active=True).order_by("name", "slug")

class CampaignDetail(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = PublicCampaignSerializer
    lookup_field = "slug"
    def get_queryset(self):
        return public_campaigns()

@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    return Response({"status": "ok"})
