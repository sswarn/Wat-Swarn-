from django.contrib import admin

from .models import Bid, Project, UserRole


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ("user", "role")
    list_filter = ("role",)
    search_fields = ("user__username", "user__email")


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("title", "status", "created_by", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("title", "description", "created_by__username")


@admin.register(Bid)
class BidAdmin(admin.ModelAdmin):
    list_display = ("project", "contractor", "amount", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("project__title", "contractor__username")
