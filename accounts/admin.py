from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, AdmissionRecord

admin.site.site_header = "MoiMingle Admin"
admin.site.site_title = "MoiMingle"

@admin.register(User)
class MoiUserAdmin(UserAdmin):
    list_display = ("username", "first_name", "course", "is_verified", "is_staff", "is_active")
    fieldsets = UserAdmin.fieldsets + (("Student", {"fields": ("course", "is_verified", "ban_reason")}),)

@admin.register(AdmissionRecord)
class AdmissionRecordAdmin(admin.ModelAdmin):
    list_display = ("admission_number", "full_name", "course", "registered", "is_admin")
    list_filter = ("registered", "is_admin")
    search_fields = ("admission_number", "full_name", "course")

from .models import Profile, ProfilePhoto

class PhotoInline(admin.TabularInline):
    model = ProfilePhoto
    extra = 0

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "full_name", "gender", "age", "looking_for")
    list_filter = ("gender", "looking_for")
    search_fields = ("user__username", "full_name")
    inlines = [PhotoInline]

from .models import Notification, ProfileView
admin.site.register(Notification)
admin.site.register(ProfileView)

from .models import Swipe, Match
admin.site.register(Swipe)
admin.site.register(Match)

from .models import Message
admin.site.register(Message)

from .models import Block, Report
admin.site.register(Block)
admin.site.register(Report)
