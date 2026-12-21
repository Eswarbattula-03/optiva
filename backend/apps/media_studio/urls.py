from django.urls import path

from . import views

app_name = "media_studio"

urlpatterns = [
    path("", views.studio_home, name="home"),
    path("banner/<int:banner_id>/delete/", views.delete_banner, name="delete_banner"),
    path("product/<int:product_id>/", views.product_media, name="product_media"),
    path("image/<int:image_id>/primary/", views.set_primary_image, name="set_primary_image"),
    path("image/<int:image_id>/delete/", views.delete_image, name="delete_image"),
    path("video/<int:video_id>/delete/", views.delete_video, name="delete_video"),
    path("model/<int:model_id>/delete/", views.delete_3d_model, name="delete_3d_model"),
    path("product/<int:product_id>/clear-360/", views.clear_frames_360, name="clear_frames_360"),
]
