from django.contrib import admin
from django.urls import path
from core import views, media_views
urlpatterns = [
    path("api/v1/manage/campaigns/<int:pk>/media/", media_views.GalleryManage.as_view()),
    path("api/v1/manage/campaigns/<int:pk>/media/<uuid:media_id>/", media_views.GalleryItem.as_view()),
    path("api/v1/media/<uuid:media_id>/<int:width>/", media_views.MediaFile.as_view()),
    path("admin/", admin.site.urls),
    path("api/v1/health/", views.health),
    path("api/v1/categories/", views.CategoryList.as_view()),
    path("api/v1/campaigns/", views.CampaignList.as_view()),
    path("api/v1/campaigns/<slug:slug>/", views.CampaignDetail.as_view()),
]
