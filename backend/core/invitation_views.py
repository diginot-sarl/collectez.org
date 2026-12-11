"""Organization invitation lifecycle. All writes lock the organization first."""
import hashlib
import secrets
from datetime import timedelta
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods, require_POST
from rest_framework import serializers
from .account_views import auth_required, parse, rate_limit
from .models import Organization, OrganizationInvitation as Invitation, OrganizationMembership as Membership
from .organization_views import Role, MANAGERS, membership, locked_membership, verified, forbidden, not_found
from .personal_views import page_result
from .transactional_email import send_organization_invitation

class InvitationInput(serializers.Serializer):
    email=serializers.EmailField(max_length=254)
    role=serializers.ChoiceField(choices=[Role.ADMIN,Role.EDITOR,Role.VIEWER])

class TokenInput(serializers.Serializer):
    token=serializers.RegexField(r"^[A-Za-z0-9_-]{43}$",min_length=43,max_length=43)

def can_invite(actor,role):
    return actor is not None and ((actor.role==Role.OWNER and role in {Role.ADMIN,Role.EDITOR,Role.VIEWER}) or (actor.role==Role.ADMIN and role in {Role.EDITOR,Role.VIEWER}))

def state(i):
    if i.accepted_at:
        return "accepted"
    if i.revoked_at:
        return "revoked"
    return "expired" if i.expires_at<=timezone.now() else "pending"

def describe(i,actor):
    return {"id":i.pk,"email":i.email,"role":i.role,"role_label":i.get_role_display(),"status":state(i),"expires_at":i.expires_at.isoformat(),"can_revoke":state(i)=="pending" and can_invite(actor,i.role)}

def invalid():
    return JsonResponse({"detail":"Invitation invalide, expirée, révoquée ou déjà utilisée."},status=400)

@never_cache
@csrf_protect
@require_http_methods(["GET","POST"])
def invitations(request,pk):
    denied=auth_required(request)
    if denied is not None:
        return denied
    actor=membership(request,pk)
    if not actor:
        return not_found()
    if actor.role not in MANAGERS:
        return forbidden()
    if request.method=="GET":
        qs=Invitation.objects.filter(organization_id=pk).order_by("-pk")
        if actor.role==Role.ADMIN:
            qs=qs.filter(role__in=[Role.EDITOR,Role.VIEWER])
        return page_result(request,qs,lambda i:describe(i,actor))
    denied=verified(request)
    if denied is not None:
        return denied
    blocked=rate_limit(request,"organization-invite",15)
    if blocked is not None:
        return blocked
    data,error=parse(request,InvitationInput)
    if error is not None:
        return error
    email=data["email"].strip().lower()
    role=data["role"]
    token=secrets.token_urlsafe(32)
    now=timezone.now()
    with transaction.atomic():
        actor=locked_membership(request,pk)
        if not actor:
            return not_found()
        if not can_invite(actor,role):
            return forbidden()
        if Membership.objects.filter(organization_id=pk,user__email__iexact=email).exists():
            return JsonResponse({"detail":"Cette adresse appartient déjà à un membre."},status=409)
        pending=Invitation.objects.filter(organization_id=pk,email__iexact=email,accepted_at__isnull=True,revoked_at__isnull=True,expires_at__gt=now)
        if any(not can_invite(actor,i.role) for i in pending):
            return forbidden()
        if Invitation.objects.filter(organization_id=pk,email__iexact=email,created_at__gt=now-timedelta(minutes=1)).exists():
            return JsonResponse({"detail":"Attendez une minute avant de renvoyer une invitation."},status=429)
        pending.update(revoked_at=now)
        i=Invitation.objects.create(organization_id=pk,email=email,role=role,invited_by=request.user,token_hash=hashlib.sha256(token.encode()).hexdigest(),expires_at=now+timedelta(days=7))
    sent=send_organization_invitation(i,token)
    return JsonResponse({**describe(i,actor),"email_sent":sent},status=201)

@never_cache
@csrf_protect
@require_http_methods(["DELETE"])
def revoke(request,pk,invitation_id):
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
        if actor.role not in MANAGERS:
            return forbidden()
        i=Invitation.objects.filter(pk=invitation_id,organization_id=pk).first()
        if not i:
            return not_found()
        if not can_invite(actor,i.role):
            return forbidden()
        if state(i)!="pending":
            return JsonResponse({"detail":"Cette invitation n’est plus en attente."},status=409)
        i.revoked_at=timezone.now()
        i.save(update_fields=["revoked_at"])
    return JsonResponse({"revoked":True})

@never_cache
@csrf_protect
@require_POST
def accept(request):
    denied=auth_required(request)
    if denied is not None:
        return denied
    denied=verified(request)
    if denied is not None:
        return denied
    blocked=rate_limit(request,"invitation-accept",20)
    if blocked is not None:
        return blocked
    data,error=parse(request,TokenInput)
    if error is not None:
        return error
    digest=hashlib.sha256(data["token"].encode()).hexdigest()
    org_id=Invitation.objects.filter(token_hash=digest).values_list("organization_id",flat=True).first()
    if not org_id:
        return invalid()
    with transaction.atomic():
        organization=Organization.objects.select_for_update().filter(pk=org_id).first()
        if not organization:
            return invalid()
        i=Invitation.objects.select_for_update().filter(token_hash=digest,organization=organization).first()
        if not i or state(i)!="pending" or i.email.lower()!=request.user.email.lower():
            return invalid()
        issuer=Membership.objects.filter(organization=organization,user_id=i.invited_by_id,user__is_active=True,user__email_verified_at__isnull=False).first()
        if not can_invite(issuer,i.role):
            return invalid()
        if Membership.objects.filter(organization=organization,user=request.user).exists():
            return JsonResponse({"detail":"Vous êtes déjà membre de cette organisation."},status=409)
        Membership.objects.create(organization=organization,user=request.user,role=i.role)
        i.accepted_at=timezone.now()
        i.save(update_fields=["accepted_at"])
        Invitation.objects.filter(organization=organization,email__iexact=request.user.email,accepted_at__isnull=True,revoked_at__isnull=True).update(revoked_at=timezone.now())
    return JsonResponse({"organization_id":organization.pk,"name":organization.name,"role":i.role})
