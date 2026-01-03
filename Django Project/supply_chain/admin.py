"""Admin configuration.

Assessment focus:
* CRUD via admin only
* Admin customisation: list_display, search, filters, inlines
"""

from __future__ import annotations

from django.contrib import admin
from django.db.models import Avg, Count

from .models import (
    Bid,
    Contractor,
    ContractorReview,
    Council,
    ManagementCompany,
    Project,
    ProjectServiceRequirement,
    ServiceType,
)


@admin.register(Council)
class CouncilAdmin(admin.ModelAdmin):
    list_display = ("name", "contact", "contact_email", "project_count", "updated_at")
    search_fields = ("name", "contact", "contact_email")
    list_filter = ("created_at",)
    prepopulated_fields = {"slug": ("name",)}

    @admin.display(ordering="project_count")
    def project_count(self, obj: Council) -> int:
        return getattr(obj, "project_count", obj.projects.count())

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(project_count=Count("projects"))


@admin.register(ServiceType)
class ServiceTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "updated_at")
    search_fields = ("name", "slug", "description")
    prepopulated_fields = {"slug": ("name",)}


class ProjectServiceRequirementInline(admin.TabularInline):
    model = ProjectServiceRequirement
    extra = 1
    autocomplete_fields = ("service_type",)


class BidInline(admin.TabularInline):
    model = Bid
    extra = 0
    fields = ("bid_type", "contractor", "management_company", "service_type", "amount_gbp", "status")
    autocomplete_fields = ("contractor", "management_company", "service_type")
    show_change_link = True


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "council",
        "status",
        "location",
        "budget_gbp",
        "start_date",
        "end_date",
        "updated_at",
    )
    list_filter = ("status", "council", "management_company_required")
    search_fields = ("title", "slug", "location", "description", "council__name")
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ("council", "selected_management_company")
    inlines = (ProjectServiceRequirementInline, BidInline)
    date_hierarchy = "created_at"


@admin.register(Contractor)
class ContractorAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "email",
        "phone",
        "location",
        "is_active",
        "service_types_list",
        "avg_rating",
        "updated_at",
    )
    search_fields = ("name", "email", "location")
    list_filter = ("is_active", "service_types")
    filter_horizontal = ("service_types",)

    @admin.display(description="Service types")
    def service_types_list(self, obj: Contractor) -> str:
        return ", ".join(obj.service_types.values_list("name", flat=True)) or "—"

    @admin.display(ordering="avg_rating", description="Avg rating")
    def avg_rating(self, obj: Contractor) -> str:
        value = getattr(obj, "avg_rating", None)
        if value is None:
            value = obj.average_rating
        return f"{value:.1f}" if value else "—"

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(avg_rating=Avg("reviews__rating"))


@admin.register(ManagementCompany)
class ManagementCompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone", "headquarters", "is_active", "updated_at")
    search_fields = ("name", "email", "headquarters")
    list_filter = ("is_active", "created_at")


@admin.register(Bid)
class BidAdmin(admin.ModelAdmin):
    list_display = (
        "project",
        "bid_type",
        "bidder_name",
        "service_type",
        "amount_gbp",
        "status",
        "submitted_at",
    )
    list_filter = ("bid_type", "status", "service_type", "project__status")
    search_fields = (
        "project__title",
        "contractor__name",
        "management_company__name",
        "message",
    )
    autocomplete_fields = ("project", "contractor", "management_company", "service_type")
    date_hierarchy = "submitted_at"

    @admin.display(description="Bidder")
    def bidder_name(self, obj: Bid) -> str:
        return obj.bidder_name


@admin.register(ContractorReview)
class ContractorReviewAdmin(admin.ModelAdmin):
    list_display = ("contractor", "project", "rating", "reviewer_name", "created_at")
    list_filter = ("rating", "created_at")
    search_fields = ("contractor__name", "project__title", "reviewer_name", "comment")
    autocomplete_fields = ("contractor", "project")


admin.site.site_header = "Supply Chain Management Admin"
admin.site.site_title = "SCM Admin"
admin.site.index_title = "Manage projects, suppliers and bids"
