"""Durable, deduplicated notifications. SMTP runs outside business transactions."""
from django.db.models import Sum
from .models import Notification,User,Payment

def enqueue(user_id,key,text,email=True):
    if not user_id:
        return
    Notification.objects.get_or_create(user_id=user_id,event_key=key,defaults={"text":text[:255],"email_state":"pending" if email else "none"})

def managers(campaign):
    if campaign.organization_id:
        return list(User.objects.filter(is_active=True,memberships__organization_id=campaign.organization_id,memberships__role__in=["owner","admin","editor"]).values_list("pk",flat=True).distinct())
    return list(User.objects.filter(pk=campaign.owner_id,is_active=True).values_list("pk",flat=True))

def campaign_event(campaign,key,label):
    for uid in managers(campaign):
        enqueue(uid,key,f"{label} : {campaign.title}")

def confirmed_contribution(payment):
    # Call within the future verified production confirmation transaction.
    # PaymentIntent UAT is never accepted here.
    if not isinstance(payment,Payment) or payment.status!=Payment.Status.CONFIRMED:
        return
    c=payment.contributor.campaign
    if payment.currency!=c.currency:
        return
    enqueue(payment.contributor.user_id,f"payment:{payment.pk}:confirmed",f"Contribution confirmée : {payment.amount} {payment.currency}. Code de contribution : {payment.contribution_code}. Conservez ce code pour toute demande d'assistance.")
    for uid in managers(c):
        enqueue(uid,f"payment:{payment.pk}:received",f"Nouvelle contribution confirmée pour {c.title} : {payment.amount} {payment.currency}.")
    total=Payment.objects.filter(contributor__campaign=c,status="confirmed",currency=c.currency).aggregate(total=Sum("amount"))["total"] or 0
    if total>=c.goal:
        campaign_event(c,f"campaign:{c.pk}:goal","Objectif de collecte atteint")
