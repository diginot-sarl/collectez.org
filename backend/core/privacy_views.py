"""Authenticated, bounded export of the user's own account records."""
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST
from rest_framework import serializers
from .account_views import auth_required,parse,rate_limit
from .models import Campaign,Payment,OrganizationMembership,Notification,SupportCase

class ExportInput(serializers.Serializer):
    password=serializers.CharField(max_length=256,trim_whitespace=False,write_only=True)

@never_cache
@csrf_protect
@require_POST
def export_data(request):
    error=auth_required(request)
    if error is not None:return error
    blocked=rate_limit(request,"privacy-export",5)
    if blocked is not None:return blocked
    data,error=parse(request,ExportInput)
    if error is not None:return error
    u=request.user
    if not u.check_password(data["password"]):
        return JsonResponse({"detail":"Mot de passe incorrect."},status=403)
    queries={
        "personal_campaigns":Campaign.objects.filter(owner=u,organization__isnull=True).order_by("pk").values("title","slug","description","goal","currency","status","reception_phone","created_at"),
        "contributions":Payment.objects.filter(contributor__user=u).order_by("pk").values("contribution_code","contributor__campaign__title","amount","currency","status","public_name","hide_amount","created_at","confirmed_at"),
        "memberships":OrganizationMembership.objects.filter(user=u).order_by("pk").values("organization__name","organization__handle","role"),
        "notifications":Notification.objects.filter(user=u).order_by("pk").values("text","read_at","created_at"),
        "support_requests":SupportCase.objects.filter(requester=u).order_by("pk").values("kind","state","description","resolution","campaign__title","payment__contribution_code","created_at","updated_at"),
    }
    result={}
    for name,qs in queries.items():
        rows=list(qs[:1001])
        if len(rows)>1000:
            return JsonResponse({"detail":"Export volumineux : contactez le service de confidentialité."},status=409)
        result[name]=rows
    response=JsonResponse({"format":"collectez-account-extract-v1","generated_at":timezone.now(),"scope":"Extrait du compte, non exhaustif","profile":{"email":u.email,"first_name":u.first_name,"last_name":u.last_name,"phone":u.phone,"date_joined":u.date_joined,"email_verified_at":u.email_verified_at},**result},json_dumps_params={"ensure_ascii":False,"indent":2})
    response["Content-Disposition"]='attachment; filename="collectez-mes-donnees.json"'
    return response
