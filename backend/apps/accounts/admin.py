from django.contrib import admin

from .models import Address, CustomerProfile, EmailVerificationToken

admin.site.register(CustomerProfile)
admin.site.register(Address)
admin.site.register(EmailVerificationToken)
