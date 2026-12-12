from django.contrib import admin
from .models import CampaignType

@admin.register(CampaignType)
class CampaignTypeAdmin(admin.ModelAdmin):
    list_display=("name","slug","active")
    list_filter=("active",)
    search_fields=("name","slug")
    prepopulated_fields={"slug":("name",)}

from .models import Payment,PaymentIntent,PaymentWebhookEvent,PaymentReconciliation

class ReadOnlyPaymentAdmin(admin.ModelAdmin):
    actions=None
    def has_add_permission(self,request):
        return False
    def has_change_permission(self,request,obj=None):
        return False
    def has_delete_permission(self,request,obj=None):
        return False

@admin.register(PaymentIntent)
class PaymentIntentAdmin(ReadOnlyPaymentAdmin):
    list_display=("reference","campaign","amount","currency","state","provider_status","updated_at")
    list_filter=("state","currency","environment")
    search_fields=("reference","provider_intent_id","provider_transaction_id","campaign__slug")
    fields=("reference","campaign","amount","currency","environment","state","provider_status","provider_intent_id","provider_transaction_id","provider_payment_id","confirmed_at","last_checked_at","cancellation_requested_at","created_at","updated_at")
    readonly_fields=fields

@admin.register(PaymentWebhookEvent)
class PaymentWebhookEventAdmin(ReadOnlyPaymentAdmin):
    list_display=("intent","provider_status","received_at")
    list_filter=("provider_status",)
    readonly_fields=("intent","body_digest","provider_status","received_at")

@admin.register(PaymentReconciliation)
class PaymentReconciliationAdmin(ReadOnlyPaymentAdmin):
    list_display=("intent","action","outcome","created_at")
    list_filter=("action","outcome")
    readonly_fields=("intent","action","outcome","created_at")

@admin.register(Payment)
class ContributionAdmin(ReadOnlyPaymentAdmin):
    list_display=("contribution_code","campaign_name","amount","currency","status","created_at")
    list_filter=("status","currency")
    list_select_related=("contributor__campaign",)
    search_fields=("=contribution_code","=reference","=provider_reference")
    fields=("contribution_code","reference","provider_reference","campaign_name","amount","currency","status","created_at","confirmed_at")
    readonly_fields=fields

    @admin.display(description="Cagnotte")
    def campaign_name(self,obj):
        return obj.contributor.campaign.title
