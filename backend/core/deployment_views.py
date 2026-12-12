import secrets
from django.core.cache import cache
from django.db import connection
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache

@never_cache
@require_GET
def ready(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        key="readiness:"+secrets.token_hex(8)
        cache.set(key,"ok",timeout=10)
        if cache.get(key)!="ok":raise RuntimeError
        cache.delete(key)
    except Exception:
        return JsonResponse({"status":"unavailable"},status=503)
    return JsonResponse({"status":"ok"})
