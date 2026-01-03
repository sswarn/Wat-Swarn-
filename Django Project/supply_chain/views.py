"""Public (read-only) views.

Assessment requirement:
* Dynamic data must come from Django models.
* CRUD is via Django Admin only (no public forms for creating/updating data).

We therefore implement read-only pages:
* Dashboard
* Project list & detail
* Contractor list & detail
* Council list & detail
"""

from __future__ import annotations

from django.db.models import Avg, Count, Prefetch, Q
from django.views.generic import DetailView, ListView, TemplateView

from .models import (
    Bid,
    Contractor,
    Council,
    Project,
    ProjectServiceRequirement,
    ServiceType,
)


class DashboardView(TemplateView):
    template_name = "supply_chain/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)

        ctx["council_count"] = Council.objects.count()
        ctx["project_count"] = Project.objects.count()
        ctx["contractor_count"] = Contractor.objects.count()
        ctx["pending_bid_count"] = Bid.objects.filter(status=Bid.Status.PENDING).count()

        ctx["projects_by_status"] = (
            Project.objects.values("status")
            .annotate(total=Count("id"))
            .order_by("status")
        )

        ctx["latest_projects"] = (
            Project.objects.select_related("council")
            .order_by("-created_at")[:5]
        )

        ctx["top_contractors"] = (
            Contractor.objects.annotate(avg_rating=Avg("reviews__rating"))
            .order_by("-avg_rating", "name")
            .prefetch_related("service_types")[:5]
        )

        return ctx


class ProjectListView(ListView):
    model = Project
    template_name = "supply_chain/project_list.html"
    context_object_name = "projects"
    paginate_by = 10

    def get_queryset(self):
        qs = (
            Project.objects.select_related("council", "selected_management_company")
            .prefetch_related(
                Prefetch(
                    "requirements",
                    queryset=ProjectServiceRequirement.objects.select_related("service_type"),
                ),
            )
            .annotate(bid_count=Count("bids", distinct=True))
            .all()
        )

        q = (self.request.GET.get("q") or "").strip()
        status = (self.request.GET.get("status") or "").strip()
        council = (self.request.GET.get("council") or "").strip()
        service = (self.request.GET.get("service") or "").strip()

        if q:
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(description__icontains=q)
                | Q(location__icontains=q)
                | Q(council__name__icontains=q)
            )
        if status:
            qs = qs.filter(status=status)
        if council:
            qs = qs.filter(council__slug=council)
        if service:
            qs = qs.filter(requirements__service_type__slug=service).distinct()

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)

        ctx["statuses"] = Project.Status.choices
        ctx["councils"] = Council.objects.order_by("name")
        ctx["services"] = ServiceType.objects.order_by("name")

        ctx["filters"] = {
            "q": (self.request.GET.get("q") or "").strip(),
            "status": (self.request.GET.get("status") or "").strip(),
            "council": (self.request.GET.get("council") or "").strip(),
            "service": (self.request.GET.get("service") or "").strip(),
        }

        return ctx


class ProjectDetailView(DetailView):
    model = Project
    template_name = "supply_chain/project_detail.html"
    context_object_name = "project"
    slug_field = "slug"
    slug_url_kwarg = "slug"

    def get_queryset(self):
        return (
            Project.objects.select_related("council", "selected_management_company")
            .prefetch_related(
                Prefetch(
                    "requirements",
                    queryset=ProjectServiceRequirement.objects.select_related("service_type"),
                ),
                Prefetch(
                    "bids",
                    queryset=Bid.objects.select_related(
                        "contractor", "management_company", "service_type"
                    ),
                ),
            )
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        project: Project = ctx["project"]

        ctx["service_bids"] = [b for b in project.bids.all() if b.bid_type == Bid.BidType.SERVICE]
        ctx["management_bids"] = [b for b in project.bids.all() if b.bid_type == Bid.BidType.MANAGEMENT]

        # Convenience: requirements in a stable order
        ctx["requirements"] = project.requirements.all()

        return ctx


class ContractorListView(ListView):
    model = Contractor
    template_name = "supply_chain/contractor_list.html"
    context_object_name = "contractors"
    paginate_by = 12

    def get_queryset(self):
        qs = Contractor.objects.annotate(avg_rating=Avg("reviews__rating")).prefetch_related("service_types")

        q = (self.request.GET.get("q") or "").strip()
        service = (self.request.GET.get("service") or "").strip()

        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(location__icontains=q))
        if service:
            qs = qs.filter(service_types__slug=service)

        return qs.order_by("-avg_rating", "name")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["services"] = ServiceType.objects.order_by("name")
        ctx["filters"] = {
            "q": (self.request.GET.get("q") or "").strip(),
            "service": (self.request.GET.get("service") or "").strip(),
        }
        return ctx


class ContractorDetailView(DetailView):
    model = Contractor
    template_name = "supply_chain/contractor_detail.html"
    context_object_name = "contractor"

    def get_queryset(self):
        return (
            Contractor.objects.annotate(avg_rating=Avg("reviews__rating"))
            .prefetch_related(
                "service_types",
                Prefetch(
                    "bids",
                    queryset=Bid.objects.select_related("project", "service_type").order_by("-submitted_at"),
                ),
                "reviews",
            )
        )


class CouncilListView(ListView):
    model = Council
    template_name = "supply_chain/council_list.html"
    context_object_name = "councils"
    paginate_by = 20

    def get_queryset(self):
        return Council.objects.annotate(project_count=Count("projects")).order_by("name")


class CouncilDetailView(DetailView):
    model = Council
    template_name = "supply_chain/council_detail.html"
    context_object_name = "council"
    slug_field = "slug"
    slug_url_kwarg = "slug"

    def get_queryset(self):
        return Council.objects.prefetch_related(
            Prefetch(
                "projects",
                queryset=Project.objects.order_by("-created_at"),
            )
        )
