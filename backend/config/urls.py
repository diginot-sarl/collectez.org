from django.contrib import admin
from django.urls import path
from core import views
urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", views.health),
    path("api/v1/categories/", views.CategoryList.as_view()),
    path("api/v1/campaigns/", views.CampaignList.as_view()),
    path("api/v1/campaigns/<slug:slug>/", views.CampaignDetail.as_view()),
]
