from django.urls import path

from . import views

app_name = "optiva_app"

urlpatterns = [
    path("", views.app_home, name="home"),
    path("devices/", views.devices_view, name="devices"),
    path("workspace/", views.workspace_view, name="workspace"),
    path("workspace/api/", views.workspace_save_api, name="workspace_api"),
    path("cinema/", views.cinema_view, name="cinema"),
    path("3d/", views.studio_3d_view, name="studio_3d"),
    path("cloud/", views.cloud_view, name="cloud"),
    path("cloud/<int:file_id>/download/", views.cloud_download, name="cloud_download"),
    path("meetings/", views.meetings_view, name="meetings"),
    path("meetings/<str:room_code>/", views.meeting_room_view, name="meeting_room"),
    path("assistant/", views.assistant_app_view, name="assistant"),
    path("settings/", views.settings_view, name="settings"),
    path("theme/toggle/", views.toggle_theme_api, name="toggle_theme"),
]
