import uuid

from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


def generate_room_code() -> str:
    return f"opt-{uuid.uuid4().hex[:6]}"


class AppPreference(models.Model):
    THEME_CHOICES = [("dark", "Dark (Obsidian)"), ("light", "Light (Gallery)")]
    ENV_CHOICES = [
        ("obsidian", "Obsidian Studio"),
        ("gallery", "Archival Gallery"),
        ("horizon", "Dusk Horizon"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="app_preferences")
    theme = models.CharField(max_length=10, choices=THEME_CHOICES, default="dark")
    workspace_environment = models.CharField(max_length=20, choices=ENV_CHOICES, default="obsidian")
    spatial_audio_enabled = models.BooleanField(default=True)
    notifications_enabled = models.BooleanField(default=True)
    auto_connect_devices = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Prefs ({self.user.username} • {self.theme})"


class OptivaDevice(models.Model):
    DEVICE_TYPES = [
        ("headset", "Vision Headset"),
        ("glasses", "AR Smart Glasses"),
        ("audio", "Spatial Audio"),
        ("band", "Neural Band"),
        ("dock", "HoloDock"),
        ("ring", "Optic Ring"),
    ]

    STATUS_CHOICES = [
        ("connected", "Connected"),
        ("standby", "Standby"),
        ("offline", "Offline"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="optiva_devices")
    name = models.CharField(max_length=120)
    device_type = models.CharField(max_length=20, choices=DEVICE_TYPES, default="headset")
    serial_number = models.CharField(max_length=64, unique=True)
    firmware_version = models.CharField(max_length=32, default="2.4.1")
    battery_level = models.PositiveSmallIntegerField(default=88)
    signal_strength = models.PositiveSmallIntegerField(default=96)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="connected")
    calibrated = models.BooleanField(default=True)
    last_synced = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-status", "name"]

    def __str__(self):
        return f"{self.name} ({self.serial_number})"


class CloudFile(models.Model):
    FOLDERS = [
        ("Documents", "Documents"),
        ("Media", "Media"),
        ("3D Models", "3D Models"),
        ("Workspaces", "Workspaces"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="cloud_files")
    title = models.CharField(max_length=180)
    folder = models.CharField(max_length=40, choices=FOLDERS, default="Documents", db_index=True)
    file = models.FileField(upload_to="cloud_vault/%Y/%m/")
    file_size = models.PositiveBigIntegerField(default=0)
    file_ext = models.CharField(max_length=16, blank=True)
    is_starred = models.BooleanField(default=False, db_index=True)
    uploaded_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-is_starred", "-uploaded_at"]

    def __str__(self):
        return self.title

    @property
    def human_size(self) -> str:
        size = float(self.file_size or 0)
        for unit in ("B", "KB", "MB", "GB"):
            if size < 1024.0:
                return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} B"
            size /= 1024.0
        return f"{size:.1f} TB"


class WorkspaceWindow(models.Model):
    WINDOW_TYPES = [
        ("note", "Spatial Note"),
        ("telemetry", "Device Telemetry"),
        ("media", "Cinema Preview"),
        ("checklist", "Focus Tasks"),
        ("clock", "World Clock"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="workspace_windows")
    title = models.CharField(max_length=100)
    window_type = models.CharField(max_length=20, choices=WINDOW_TYPES, default="note")
    content = models.TextField(blank=True)
    pos_x = models.IntegerField(default=80)
    pos_y = models.IntegerField(default=60)
    pos_z = models.IntegerField(default=0)
    width = models.PositiveIntegerField(default=290)
    is_pinned = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.title} ({self.user.username})"


class MeetingRoom(models.Model):
    host = models.ForeignKey(User, on_delete=models.CASCADE, related_name="hosted_meetings")
    title = models.CharField(max_length=160)
    room_code = models.CharField(max_length=24, unique=True, default=generate_room_code, db_index=True)
    description = models.CharField(max_length=280, blank=True)
    scheduled_for = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-scheduled_for"]

    def __str__(self):
        return f"{self.title} ({self.room_code})"
