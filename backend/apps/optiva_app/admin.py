from django.contrib import admin

from .models import AppPreference, CloudFile, MeetingRoom, OptivaDevice, WorkspaceWindow

admin.site.register(AppPreference)
admin.site.register(OptivaDevice)
admin.site.register(CloudFile)
admin.site.register(WorkspaceWindow)
admin.site.register(MeetingRoom)
