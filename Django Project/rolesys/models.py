from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class UserRole(models.Model):
    class Role(models.TextChoices):
        COUNCIL = "COUNCIL", "Council"
        CONTRACTOR = "CONTRACTOR", "Contractor"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="user_role",
    )
    role = models.CharField(max_length=20, choices=Role.choices)

    def __str__(self) -> str:
        return f"{self.user.username} ({self.role})"


class Project(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="council_projects",
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        # Enforce: projects can only be created by Council users.
        if self.created_by_id:
            role = getattr(getattr(self.created_by, "user_role", None), "role", None)
            if role != UserRole.Role.COUNCIL:
                raise ValidationError("Only Council users can create projects.")

    def __str__(self) -> str:
        return self.title


class Bid(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="bids")
    contractor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="contractor_bids",
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("project", "contractor")  # one active bid per project per contractor

    def clean(self):
        # Enforce: bids can only be created by Contractor users.
        if self.contractor_id:
            role = getattr(getattr(self.contractor, "user_role", None), "role", None)
            if role != UserRole.Role.CONTRACTOR:
                raise ValidationError("Only Contractor users can place bids.")
        # Enforce: cannot bid on rejected projects
        if self.project_id and self.project.status == Project.Status.REJECTED:
            raise ValidationError("You cannot bid on a rejected project.")

    def __str__(self) -> str:
        return f"Bid #{self.pk} - {self.project.title} - {self.contractor.username}"
