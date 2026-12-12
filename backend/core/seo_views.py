from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache
from .models import Campaign,Organization

@never_cache
@require_GET
def public_urls(request):
    # Only URL fields, no descriptions, contacts or financial records.
    # Fail explicitly rather than silently truncate at sitemap scale limit.
    limit=20000
    campaigns=list(Campaign.objects.filter(status=Campaign.Status.PUBLISHED).order_by("pk").values("slug","organization__handle","published_at")[:limit+1])
    organizations=list(Organization.objects.exclude(handle__isnull=True).exclude(handle="").order_by("pk").values_list("handle",flat=True)[:limit+1])
    if len(campaigns)>limit or len(organizations)>limit:
        return JsonResponse({"detail":"Sitemap index pagination required."},status=503)
    return JsonResponse({"campaigns":[{"slug":c["slug"],"organization_handle":c["organization__handle"],"published_at":c["published_at"]} for c in campaigns],"organizations":organizations})
