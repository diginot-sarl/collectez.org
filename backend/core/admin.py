from django.contrib import admin
from .models import CampaignType

@admin.register(CampaignType)
class CampaignTypeAdmin(admin.ModelAdmin):
    list_display=("name","slug","active")
    list_filter=("active",)
    search_fields=("name","slug")
    prepopulated_fields={"slug":("name",)}

from .models import PaymentIntent,PaymentWebhookEvent,PaymentReconciliation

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
