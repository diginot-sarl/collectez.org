from django.contrib import admin
from django.urls import path
from core import views, media_views, account_views, email_views, personal_views
urlpatterns = [
    path("api/v1/account/avatar/", personal_views.avatar),
    path("api/v1/account/campaigns/", personal_views.campaigns),
    path("api/v1/account/contributions/", personal_views.contributions),
    path("api/v1/auth/verification/resend/", email_views.resend_verification),
    path("api/v1/auth/verification/confirm/", email_views.verify_email),
    path("api/v1/auth/password/forgot/", email_views.forgot_password),
    path("api/v1/auth/password/reset/", email_views.reset_password),
    path("api/v1/auth/session/", account_views.session),
    path("api/v1/auth/signup/", account_views.signup),
    path("api/v1/auth/login/", account_views.signin),
    path("api/v1/auth/logout/", account_views.signout),
    path("api/v1/auth/profile/", account_views.profile),
    path("api/v1/auth/password/", account_views.password_change),
    path("api/v1/manage/campaigns/<int:pk>/media/", media_views.GalleryManage.as_view()),
    path("api/v1/manage/campaigns/<int:pk>/media/<uuid:media_id>/", media_views.GalleryItem.as_view()),
    path("api/v1/media/<uuid:media_id>/<int:width>/", media_views.MediaFile.as_view()),
    path("admin/", admin.site.urls),
    path("api/v1/health/", views.health),
    path("api/v1/categories/", views.CategoryList.as_view()),
    path("api/v1/campaigns/", views.CampaignList.as_view()),
    path("api/v1/campaigns/<slug:slug>/", views.CampaignDetail.as_view()),
]
