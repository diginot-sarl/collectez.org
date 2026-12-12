"""Private account resources, always scoped to the current authenticated user."""
import logging
import uuid
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.paginator import Paginator
from django.db import transaction
from django.http import FileResponse, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_http_methods
from .account_views import auth_required, rate_limit, response
from .image_processing import optimize_image
from .models import Campaign, Payment, User

logger = logging.getLogger(__name__)

def cleanup(key):
    if key:
        try:
            default_storage.delete(key)
        except Exception:
            logger.warning("Private avatar cleanup failed")

@never_cache
@require_http_methods(["GET", "POST", "DELETE"])
@csrf_protect
def avatar(request):
    denied = auth_required(request)
    if denied is not None:
        return denied
    if request.method == "GET":
        if not request.user.avatar_key:
            return JsonResponse({"detail":"Photo absente."},status=404)
        try:
            file = default_storage.open(request.user.avatar_key,"rb")
        except FileNotFoundError:
            return JsonResponse({"detail":"Photo absente."},status=404)
        result = FileResponse(file,content_type="image/webp")
        result["X-Content-Type-Options"] = "nosniff"
        return result
    blocked = rate_limit(request,"avatar",20)
    if blocked is not None:
        return blocked
    if request.method == "DELETE":
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=request.user.pk)
            old = user.avatar_key
            user.avatar_key = ""
            user.save(update_fields=["avatar_key"])
            transaction.on_commit(lambda: cleanup(old))
        request.user = user
        return response(request)
    file = request.FILES.get("image")
    if not file or len(request.FILES.getlist("image")) != 1:
        return JsonResponse({"detail":"Sélectionnez une seule image."},status=400)
    try:
        image = optimize_image(file,widths=(512,),targets=(60*1024,))[0]
    except ValidationError as exc:
        return JsonResponse({"detail":exc.messages[0]},status=400)
    key = default_storage.save(f"private/avatars/{uuid.uuid4().hex}.webp",ContentFile(image["data"]))
    try:
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=request.user.pk)
            old = user.avatar_key
            user.avatar_key = key
            user.save(update_fields=["avatar_key"])
            transaction.on_commit(lambda: cleanup(old))
    except Exception:
        cleanup(key)
        raise
    request.user = user
    return response(request)

def page_result(request, qs, serializer):
    page = Paginator(qs,20).get_page(request.GET.get("page",1))
    return JsonResponse({"results":[serializer(row) for row in page.object_list],
        "page":page.number,"pages":page.paginator.num_pages,"count":page.paginator.count})

@never_cache
@require_GET
def campaigns(request):
    denied = auth_required(request)
    if denied is not None:
        return denied
    qs = Campaign.objects.filter(owner=request.user,organization__isnull=True).exclude(status=Campaign.Status.DISCARDED).order_by("-created_at","-pk")
    return page_result(request,qs,lambda c:{"id":c.pk,"title":c.title,"slug":c.slug,
        "status":c.status,"goal":str(c.goal),"currency":c.currency,"created_at":c.created_at.isoformat()})

@never_cache
@require_GET
def contributions(request):
    denied = auth_required(request)
    if denied is not None:
        return denied
    qs = Payment.objects.filter(contributor__user=request.user).select_related("contributor__campaign").order_by("-created_at","-pk")
    return page_result(request,qs,lambda p:{"reference":str(p.reference),"contribution_code":p.contribution_code,
        "campaign_title":p.contributor.campaign.title,"campaign_slug":p.contributor.campaign.slug,
        "campaign_public":p.contributor.campaign.status==Campaign.Status.PUBLISHED,
        "amount":str(p.amount),"currency":p.currency,"status":p.status,"created_at":p.created_at.isoformat()})
