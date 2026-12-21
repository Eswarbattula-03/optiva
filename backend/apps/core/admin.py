from django.contrib import admin

from .models import ContactMessage, HeroBanner, Newsletter, SiteSetting, Testimonial

admin.site.register(ContactMessage)
admin.site.register(Newsletter)
admin.site.register(HeroBanner)
admin.site.register(Testimonial)
admin.site.register(SiteSetting)
