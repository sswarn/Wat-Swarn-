"""Domain models for the Supply Chain Management (construction) app.

The model layer is intentionally relational and "industry realistic":

* Councils publish Projects.
* Projects declare required ServiceTypes (e.g., Excavation, Surfacing) via a
  through model that can store requirement metadata.
* Contractors offer one or more ServiceTypes.
* Contractors and ManagementCompanies submit Bids for a Project.

CRUD is performed via Django Admin (assessment requirement).
"""

from __future__ import annotations

from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q


class TimeStampedModel(models.Model):
    """Abstract base model providing created/updated audit fields."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Council(TimeStampedModel):
    """Local authority publishing construction projects."""

    name = models.CharField(max_length=100, unique=True)
    contact = models.CharField(max_length=100)
    contact_email = models.EmailField()

    slug = models.SlugField(max_length=120, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.name} Council"


class ServiceType(TimeStampedModel):
    """A specialist service required for a project (e.g., Excavation)."""

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:  # pragma: no cover
        return self.name


class Contractor(TimeStampedModel):
    """A contractor company that can provide one or more ServiceTypes."""

    name = models.CharField(max_length=140, unique=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    website = models.URLField(blank=True)
    location = models.CharField(max_length=120, blank=True)

    is_active = models.BooleanField(default=True)

    service_types = models.ManyToManyField(
        ServiceType,
        related_name="contractors",
        blank=True,
        help_text="Services this contractor can deliver.",
    )

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:  # pragma: no cover
        return self.name

    @property
    def average_rating(self) -> Decimal:
        """Average rating from ContractorReview (1–5)."""

        agg = self.reviews.aggregate(avg=models.Avg("rating"))
        return Decimal(str(agg["avg"] or 0)).quantize(Decimal("0.0"))


class ManagementCompany(TimeStampedModel):
    """An overall project management company (mandatory role on each project)."""

    name = models.CharField(max_length=140, unique=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    website = models.URLField(blank=True)
    headquarters = models.CharField(max_length=120, blank=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:  # pragma: no cover
        return self.name


class Project(TimeStampedModel):
    """Construction project posted by a Council."""

    class Status(models.TextChoices):
        PLANNED = "planned", "Planned"
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    title = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True)
    description = models.TextField()
    location = models.CharField(max_length=160)
    budget_gbp = models.DecimalField(max_digits=12, decimal_places=2)

    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PLANNED)

    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    council = models.ForeignKey(Council, on_delete=models.CASCADE, related_name="projects")

    # Requirements: the service types required for this project.
    required_services = models.ManyToManyField(
        ServiceType,
        through="ProjectServiceRequirement",
        related_name="projects_requiring",
        blank=True,
    )

    management_company_required = models.BooleanField(
        default=True,
        help_text="Construction projects must include an overall project management company.",
    )
    selected_management_company = models.ForeignKey(
        ManagementCompany,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="managed_projects",
        help_text="Optional: chosen management company once awarded.",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:  # pragma: no cover
        return self.title


class ProjectServiceRequirement(TimeStampedModel):
    """Through model describing required ServiceTypes for a Project."""

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="requirements")
    service_type = models.ForeignKey(ServiceType, on_delete=models.CASCADE, related_name="requirements")

    contractors_needed = models.PositiveSmallIntegerField(default=1)
    notes = models.CharField(max_length=240, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["project", "service_type"],
                name="unique_service_requirement_per_project",
            )
        ]
        ordering = ["service_type__name"]

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.project.title}: {self.service_type.name} (x{self.contractors_needed})"


class Bid(TimeStampedModel):
    """Bid submitted to participate in a Project.

    A bid can be for:
    * a ServiceType role (submitted by a Contractor)
    * the overall management role (submitted by a ManagementCompany)

    This single model keeps the schema easy to query and present in the UI.
    Constraints ensure only one bidder type is set.
    """

    class BidType(models.TextChoices):
        SERVICE = "service", "Service Bid"
        MANAGEMENT = "management", "Management Bid"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="bids")

    bid_type = models.CharField(max_length=12, choices=BidType.choices)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)

    # For SERVICE bids
    contractor = models.ForeignKey(
        Contractor,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="bids",
    )
    service_type = models.ForeignKey(
        ServiceType,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="bids",
    )

    # For MANAGEMENT bids
    management_company = models.ForeignKey(
        ManagementCompany,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="bids",
    )

    amount_gbp = models.DecimalField(max_digits=12, decimal_places=2)
    message = models.TextField(blank=True)

    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]
        indexes = [
            models.Index(fields=["project", "bid_type", "status"]),
        ]
        constraints = [
            # --- Data integrity rules for bidder type ---
            models.CheckConstraint(
                name="bid_service_requires_contractor_and_service_type",
                check=(
                    # NOTE: Python scoping rules mean the nested BidType class isn't
                    # directly visible inside Meta. We therefore use the stored
                    # database values ("service" / "management") in constraints.
                    Q(bid_type="service", contractor__isnull=False, service_type__isnull=False, management_company__isnull=True)
                    | Q(bid_type="management", contractor__isnull=True, service_type__isnull=True, management_company__isnull=False)
                ),
            ),
            # --- Prevent duplicate bids for the same role ---
            models.UniqueConstraint(
                fields=["project", "contractor", "service_type"],
                condition=Q(bid_type="service"),
                name="unique_service_bid_per_contractor_role",
            ),
            models.UniqueConstraint(
                fields=["project", "management_company"],
                condition=Q(bid_type="management"),
                name="unique_management_bid_per_company",
            ),
        ]

    def __str__(self) -> str:  # pragma: no cover
        return f"Bid for {self.project.title} ({self.get_bid_type_display()})"

    @property
    def bidder_name(self) -> str:
        if self.bid_type == self.BidType.SERVICE and self.contractor:
            return self.contractor.name
        if self.bid_type == self.BidType.MANAGEMENT and self.management_company:
            return self.management_company.name
        return "—"


class ContractorReview(TimeStampedModel):
    """Simple rating system for Contractors (extension feature)."""

    class Rating(models.IntegerChoices):
        ONE = 1, "1 - Poor"
        TWO = 2, "2 - Fair"
        THREE = 3, "3 - Good"
        FOUR = 4, "4 - Very good"
        FIVE = 5, "5 - Excellent"

    contractor = models.ForeignKey(Contractor, on_delete=models.CASCADE, related_name="reviews")
    project = models.ForeignKey(
        Project,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="contractor_reviews",
    )

    reviewer_name = models.CharField(max_length=120, blank=True)
    rating = models.PositiveSmallIntegerField(
        choices=Rating.choices,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    comment = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.contractor.name} - {self.rating}/5"
