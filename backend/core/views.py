from decimal import Decimal
from django.db.models import Sum, Q, Value, DecimalField
from django.db.models.functions import Coalesce
from rest_framework import generics, serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .models import Campaign, Payment

class PublicCampaignSerializer(serializers.ModelSerializer):
    collected = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    category = serializers.CharField(source="campaign_type.name")
    organization = serializers.CharField(source="organization.name", allow_null=True)
    class Meta:
        model = Campaign
        fields = ("slug", "title", "description", "goal", "collected", "currency", "cover_url", "category", "organization", "published_at")

def public_campaigns():
    return Campaign.objects.filter(status=Campaign.Status.PUBLISHED).select_related("campaign_type", "organization").annotate(
        collected=Coalesce(Sum("contributors__payments__amount", filter=Q(contributors__payments__status=Payment.Status.CONFIRMED,
            contributors__payments__currency=models_currency())), Value(Decimal("0")), output_field=DecimalField(max_digits=14, decimal_places=2))
    ).order_by("-published_at", "-pk")

def models_currency():
    from django.db.models import F
    return F("currency")

class CampaignList(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = PublicCampaignSerializer
    def get_queryset(self):
        return public_campaigns()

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
