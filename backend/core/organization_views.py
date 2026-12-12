"""Organization management: every operation checks membership, not the creator field."""
import re
import uuid
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import IntegrityError, transaction
from django.http import FileResponse, JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_http_methods
from rest_framework import serializers
from .account_views import auth_required, parse, rate_limit
from .image_processing import optimize_image
from .models import Organization, OrganizationMembership, OrganizationInvitation, Campaign
from .personal_views import cleanup, page_result

Role = OrganizationMembership.Role
MANAGERS = {Role.OWNER, Role.ADMIN}
ASSIGNABLE = {Role.ADMIN, Role.EDITOR, Role.VIEWER}
RESERVED = {"admin","api","account","login","signup","organizations","campaigns","collectez","support","help","www"}

class OrgInput(serializers.Serializer):
    name = serializers.CharField(max_length=160)
    handle = serializers.RegexField(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", min_length=3,max_length=60)
    description = serializers.CharField(max_length=5000,allow_blank=True,required=False,default="")
    def validate_handle(self,value):
        if value in RESERVED:
            raise serializers.ValidationError("Identifiant réservé.")
        return value

class OrgEdit(serializers.Serializer):
    name = serializers.CharField(max_length=160)
    description = serializers.CharField(max_length=5000,allow_blank=True)

class RoleInput(serializers.Serializer):
    role = serializers.ChoiceField(choices=[Role.ADMIN,Role.EDITOR,Role.VIEWER])

def not_found():
    return JsonResponse({"detail":"Organisation ou membre introuvable."},status=404)

def forbidden():
    return JsonResponse({"detail":"Vous ne disposez pas de cette permission."},status=403)

def verified(request):
    if not request.user.email_verified_at:
        return JsonResponse({"detail":"Confirmez votre adresse email avant cette action."},status=403)
    return None

def public_data(org):
    return {"name":org.name,"handle":org.handle,"description":org.description,
        "logo_url":f"/api/v1/public/organizations/{org.handle}/logo" if org.handle and org.logo_key else None}

def private_data(m):
    org=m.organization
    return {**public_data(org),"id":org.pk,"role":m.role,"role_label":m.get_role_display(),
        "can_edit":m.role in MANAGERS,"can_manage_members":m.role in MANAGERS}

def membership(request,pk):
    return OrganizationMembership.objects.select_related("organization").filter(
        organization_id=pk,user=request.user).first()

def locked_membership(request,pk):
    # Serialize writes for an organization, including role revocation and later invitations.
    organization=Organization.objects.select_for_update().filter(pk=pk).first()
    if not organization:
        return None
    return membership(request,pk)

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def organizations(request):
    denied=auth_required(request)
    if denied is not None:
        return denied
    if request.method=="GET":
        qs=OrganizationMembership.objects.filter(user=request.user).select_related("organization").order_by("organization__name","pk")
        return page_result(request,qs,private_data)
    denied=verified(request)
    if denied is not None:
        return denied
    blocked=rate_limit(request,"organization-create",10)
    if blocked is not None:
        return blocked
    data,error=parse(request,OrgInput)
    if error is not None:
        return error
    try:
        with transaction.atomic():
            org=Organization.objects.create(created_by=request.user,**data)
            member=OrganizationMembership.objects.create(organization=org,user=request.user,role=Role.OWNER)
    except IntegrityError:
        return JsonResponse({"detail":"Cet identifiant est déjà utilisé."},status=409)
    return JsonResponse(private_data(member),status=201)

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def organization(request,pk):
    denied=auth_required(request)
    if denied is not None:
        return denied
    if request.method=="GET":
        member=membership(request,pk)
        if not member:
            return not_found()
        data=private_data(member)
        data["campaign_count"]=Campaign.objects.filter(organization_id=pk).exclude(status=Campaign.Status.DISCARDED).count()
        return JsonResponse(data)
    denied=verified(request)
    if denied is not None:
        return denied
    data,error=parse(request,OrgEdit)
    if error is not None:
        return error
    with transaction.atomic():
        member=locked_membership(request,pk)
        if not member:
            return not_found()
        if member.role not in MANAGERS:
            return forbidden()
        org=member.organization
        org.name=data["name"]
        org.description=data["description"]
        org.save(update_fields=["name","description"])
        return JsonResponse(private_data(member))

@never_cache
@require_GET
def members(request,pk):
    denied=auth_required(request)
    if denied is not None:
        return denied
    member=membership(request,pk)
    if not member:
        return not_found()
    qs=OrganizationMembership.objects.filter(organization_id=pk).select_related("user").order_by("pk")
    def row(m):
        result={"id":m.pk,"name":m.user.get_full_name() or "Membre","role":m.role,"role_label":m.get_role_display(),
            "can_manage":may_manage(member,m),"is_self":m.user_id==request.user.pk}
        if member.role in MANAGERS or m.user_id==request.user.pk:
            result["email"]=m.user.email
        return result
    return page_result(request,qs,row)

def may_manage(actor,target):
    if actor.pk==target.pk or target.role==Role.OWNER:
        return False
    return actor.role==Role.OWNER or (actor.role==Role.ADMIN and target.role in {Role.EDITOR,Role.VIEWER})

@never_cache
@csrf_protect
@require_http_methods(["POST","DELETE"])
def member_detail(request,pk,member_id):
    denied=auth_required(request)
    if denied is not None:
        return denied
    denied=verified(request)
    if denied is not None:
        return denied
    with transaction.atomic():
        actor=locked_membership(request,pk)
        if not actor:
            return not_found()
        target=OrganizationMembership.objects.filter(organization_id=pk,pk=member_id).first()
        if not target:
            return not_found()
        if not may_manage(actor,target):
            return forbidden()
        if request.method=="DELETE":
            OrganizationInvitation.objects.filter(organization_id=pk,invited_by_id=target.user_id,accepted_at__isnull=True,revoked_at__isnull=True).update(revoked_at=timezone.now())
            target.delete()
            return JsonResponse({"removed":True})
        data,error=parse(request,RoleInput)
        if error is not None:
            return error
        if actor.role==Role.ADMIN and data["role"]==Role.ADMIN:
            return forbidden()
        if target.role != data["role"]:
            OrganizationInvitation.objects.filter(organization_id=pk,invited_by_id=target.user_id,accepted_at__isnull=True,revoked_at__isnull=True).update(revoked_at=timezone.now())
            target.role=data["role"]
            target.save(update_fields=["role"])
        return JsonResponse({"role":target.role})

@never_cache
@csrf_protect
@require_http_methods(["POST","DELETE"])
def logo(request,pk):
    denied=auth_required(request)
    if denied is not None:
        return denied
    denied=verified(request)
    if denied is not None:
        return denied
    member=membership(request,pk)
    if not member:
        return not_found()
    if member.role not in MANAGERS:
        return forbidden()
    blocked=rate_limit(request,"organization-logo",20)
    if blocked is not None:
        return blocked
    key=""
    if request.method=="POST":
        file=request.FILES.get("image")
        if not file or len(request.FILES.getlist("image"))!=1:
            return JsonResponse({"detail":"Sélectionnez une image."},status=400)
        try:
            image=optimize_image(file,widths=(512,),targets=(80*1024,))[0]
        except ValidationError as exc:
            return JsonResponse({"detail":exc.messages[0]},status=400)
        key=default_storage.save(f"organizations/logos/{uuid.uuid4().hex}.webp",ContentFile(image["data"]))
    try:
        with transaction.atomic():
            member=locked_membership(request,pk)
            if not member or member.role not in MANAGERS:
                cleanup(key)
                return not_found() if not member else forbidden()
            org=member.organization
            old=org.logo_key
            org.logo_key=key
            org.save(update_fields=["logo_key"])
            transaction.on_commit(lambda:cleanup(old))
            return JsonResponse(private_data(member))
    except Exception:
        cleanup(key)
        raise

@require_GET
def public_profile(request,handle):
    org=Organization.objects.filter(handle=handle).first()
    if not org:
        return not_found()
    return JsonResponse(public_data(org))

@require_GET
def public_logo(request,handle):
    org=Organization.objects.filter(handle=handle).first()
    if not org or not org.logo_key:
        return not_found()
    try:
        file=default_storage.open(org.logo_key,"rb")
    except FileNotFoundError:
        return not_found()
    result=FileResponse(file,content_type="image/webp")
    result["Cache-Control"]="public, max-age=60, must-revalidate"
    result["X-Content-Type-Options"]="nosniff"
    return result
