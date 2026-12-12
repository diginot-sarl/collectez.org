from django.contrib import admin
from .models import CampaignType

@admin.register(CampaignType)
class CampaignTypeAdmin(admin.ModelAdmin):
    list_display=("name","slug","active")
    list_filter=("active",)
    search_fields=("name","slug")
    prepopulated_fields={"slug":("name",)}
