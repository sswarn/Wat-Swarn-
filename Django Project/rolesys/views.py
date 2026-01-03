from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .decorators import role_required, staff_required
from .forms import (BidForm, ProjectForm, RoleLoginForm, AdminBidForm, AdminProjectForm, AdminUserCreateForm, AdminUserUpdateForm)
from .models import Bid, Project, UserRole


# ---------------------------
# Logins / Logouts
# ---------------------------

def council_login(request):
    if request.user.is_authenticated and getattr(getattr(request.user, "user_role", None), "role", None) == UserRole.Role.COUNCIL:
        return redirect("rolesys:council_dashboard")

    form = RoleLoginForm(request.POST or None, required_role=UserRole.Role.COUNCIL)
    if request.method == "POST" and form.is_valid():
        login(request, form.user)
        return redirect("rolesys:council_dashboard")
    return render(request, "rolesys/council/login.html", {"form": form})


def council_logout(request):
    logout(request)
    return redirect("rolesys:council_login")


def contractor_login(request):
    if request.user.is_authenticated and getattr(getattr(request.user, "user_role", None), "role", None) == UserRole.Role.CONTRACTOR:
        return redirect("rolesys:contractor_dashboard")

    form = RoleLoginForm(request.POST or None, required_role=UserRole.Role.CONTRACTOR)
    if request.method == "POST" and form.is_valid():
        login(request, form.user)
        return redirect("rolesys:contractor_dashboard")
    return render(request, "rolesys/contractor/login.html", {"form": form})


def contractor_logout(request):
    logout(request)
    return redirect("rolesys:contractor_login")


def admin_panel_login(request):
    if request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser):
        return redirect("rolesys:admin_panel_dashboard")

    form = RoleLoginForm(request.POST or None, require_staff=True)
    if request.method == "POST" and form.is_valid():
        login(request, form.user)
        return redirect("rolesys:admin_panel_dashboard")
    return render(request, "rolesys/admin_panel/login.html", {"form": form})


def admin_panel_logout(request):
    logout(request)
    return redirect("rolesys:admin_panel_login")


# ---------------------------
# Council
# ---------------------------

@role_required(UserRole.Role.COUNCIL, "rolesys:council_login")
def council_dashboard(request):
    # Council users should only see/manage their own projects and the bids on them.
    user_projects = Project.objects.filter(created_by=request.user)
    user_bids = Bid.objects.filter(project__created_by=request.user)

    stats = {
        "total_projects": user_projects.count(),
        "pending_projects": user_projects.filter(status=Project.Status.PENDING).count(),
        "accepted_projects": user_projects.filter(status=Project.Status.ACCEPTED).count(),
        "rejected_projects": user_projects.filter(status=Project.Status.REJECTED).count(),
        "total_bids": user_bids.count(),
    }

    recent_projects = user_projects.select_related("created_by").order_by("-created_at")[:8]
    recent_bids = user_bids.select_related("project", "contractor").order_by("-created_at")[:8]

    return render(
        request,
        "rolesys/council/dashboard.html",
        {"stats": stats, "recent_projects": recent_projects, "recent_bids": recent_bids},
    )


@role_required(UserRole.Role.COUNCIL, "rolesys:council_login")
def council_project_new(request):
    form = ProjectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.created_by = request.user
        project.status = Project.Status.PENDING
        project.full_clean()
        project.save()
        messages.success(request, "Project created and marked as PENDING.")
        return redirect("rolesys:council_projects")
    return render(request, "rolesys/council/project_new.html", {"form": form})


@role_required(UserRole.Role.COUNCIL, "rolesys:council_login")
def council_projects(request):
    projects = Project.objects.filter(created_by=request.user).select_related("created_by").order_by("-created_at")
    return render(request, "rolesys/council/projects.html", {"projects": projects})


@role_required(UserRole.Role.COUNCIL, "rolesys:council_login")
def council_project_accept(request, id):
    project = get_object_or_404(Project, pk=id, created_by=request.user)
    project.status = Project.Status.ACCEPTED
    project.save(update_fields=["status", "updated_at"])
    messages.success(request, f'Project "{project.title}" accepted.')
    return redirect("rolesys:council_projects")


@role_required(UserRole.Role.COUNCIL, "rolesys:council_login")
def council_project_reject(request, id):
    project = get_object_or_404(Project, pk=id, created_by=request.user)
    project.status = Project.Status.REJECTED
    project.save(update_fields=["status", "updated_at"])
    messages.warning(request, f'Project "{project.title}" rejected.')
    return redirect("rolesys:council_projects")


@role_required(UserRole.Role.COUNCIL, "rolesys:council_login")
def council_bids(request):
    # Council should only see/manage bids for projects they created.
    bids = (
        Bid.objects.select_related("project", "contractor")
        .filter(project__created_by=request.user)
        .order_by("-created_at")
    )
    return render(request, "rolesys/council/bids.html", {"bids": bids})


@role_required(UserRole.Role.COUNCIL, "rolesys:council_login")
def council_project_bids(request, id):
    """List and manage bids for a single project.

    Academic note: Councils typically do not *create* bids; contractors do.
    The Council's CRUD responsibility here is primarily READ + UPDATE (decisioning).
    """
    project = get_object_or_404(Project, pk=id, created_by=request.user)
    bids = (
        Bid.objects.filter(project=project)
        .select_related("contractor", "project")
        .order_by("-created_at")
    )
    winning_bid = bids.filter(status=Bid.Status.ACCEPTED).first()

    return render(
        request,
        "rolesys/council/project_bids.html",
        {"project": project, "bids": bids, "winning_bid": winning_bid},
    )




@role_required(UserRole.Role.COUNCIL, "rolesys:council_login")
def council_bid_accept(request, id):
    bid = get_object_or_404(Bid.objects.select_related("project", "contractor"), pk=id)

    # Ownership check: councils can only manage bids on their own projects
    if bid.project.created_by_id != request.user.id:
        messages.error(request, "You do not have permission to manage bids for this project.")
        return redirect("rolesys:council_bids")

    # Only allow decisioning bids for projects that are ACCEPTED
    if bid.project.status != Project.Status.ACCEPTED:
        messages.error(request, "You can only accept bids for ACCEPTED projects.")
        return redirect("rolesys:council_bids")

    # Prevent accepting multiple bids for same project
    if Bid.objects.filter(project=bid.project, status=Bid.Status.ACCEPTED).exclude(pk=bid.pk).exists():
        messages.error(request, "A bid has already been accepted for this project.")
        return redirect("rolesys:council_bids")

    bid.status = Bid.Status.ACCEPTED
    bid.save(update_fields=["status"])

    # Reject all other bids on the same project (typical procurement flow)
    Bid.objects.filter(project=bid.project).exclude(pk=bid.pk).update(status=Bid.Status.REJECTED)

    messages.success(
        request,
        f'Accepted bid of {bid.amount} from "{bid.contractor.username}" for project "{bid.project.title}". '
        "All other bids for this project were rejected."
    )
    return redirect("rolesys:council_bids")


@role_required(UserRole.Role.COUNCIL, "rolesys:council_login")
def council_bid_reject(request, id):
    bid = get_object_or_404(Bid.objects.select_related("project", "contractor"), pk=id)

    # Ownership check: councils can only manage bids on their own projects
    if bid.project.created_by_id != request.user.id:
        messages.error(request, "You do not have permission to manage bids for this project.")
        return redirect("rolesys:council_bids")
    bid.status = Bid.Status.REJECTED
    bid.save(update_fields=["status"])
    messages.warning(
        request,
        f'Rejected bid of {bid.amount} from "{bid.contractor.username}" for project "{bid.project.title}".'
    )
    return redirect("rolesys:council_bids")


# ---------------------------
# Contractor
# ---------------------------

@role_required(UserRole.Role.CONTRACTOR, "rolesys:contractor_login")
def contractor_dashboard(request):
    available_projects = Project.objects.filter(status=Project.Status.ACCEPTED).order_by("-created_at")[:8]
    my_bids = Bid.objects.filter(contractor=request.user).select_related("project")[:8]

    stats = {
        "available_projects": Project.objects.filter(status=Project.Status.ACCEPTED).count(),
        "my_bids": Bid.objects.filter(contractor=request.user).count(),
        "my_pending": Bid.objects.filter(contractor=request.user, status=Bid.Status.PENDING).count(),
        "my_accepted": Bid.objects.filter(contractor=request.user, status=Bid.Status.ACCEPTED).count(),
    }

    return render(
        request,
        "rolesys/contractor/dashboard.html",
        {"available_projects": available_projects, "my_bids": my_bids, "stats": stats},
    )


@role_required(UserRole.Role.CONTRACTOR, "rolesys:contractor_login")
def contractor_projects(request):
    projects = Project.objects.filter(status=Project.Status.ACCEPTED).order_by("-created_at")
    my_bid_map = {b.project_id: b for b in Bid.objects.filter(contractor=request.user, project__in=projects)}
    return render(request, "rolesys/contractor/projects.html", {"projects": projects, "my_bid_map": my_bid_map})


@role_required(UserRole.Role.CONTRACTOR, "rolesys:contractor_login")
def contractor_project_bid(request, id):
    project = get_object_or_404(Project, pk=id, status=Project.Status.ACCEPTED)

    # If already bid, allow update by creating new? We enforce unique, so update amount/status reset pending.
    existing = Bid.objects.filter(project=project, contractor=request.user).first()

    form = BidForm(request.POST or None, instance=existing)
    if request.method == "POST" and form.is_valid():
        bid = form.save(commit=False)
        bid.project = project
        bid.contractor = request.user
        # Reset status on re-bid
        bid.status = Bid.Status.PENDING
        bid.full_clean()
        bid.save()
        messages.success(request, "Your bid has been submitted.")
        return redirect("rolesys:contractor_projects")

    return render(request, "rolesys/contractor/bid_new.html", {"project": project, "form": form, "existing": existing})


@role_required(UserRole.Role.CONTRACTOR, "rolesys:contractor_login")
def contractor_bids(request):
    bids = Bid.objects.filter(contractor=request.user).select_related("project").order_by("-created_at")
    return render(request, "rolesys/contractor/bids.html", {"bids": bids})


# ---------------------------
# Admin Panel (additional UI)
# ---------------------------

@staff_required("rolesys:admin_panel_login")
def admin_panel_dashboard(request):
    stats = {
        "council_users": UserRole.objects.filter(role=UserRole.Role.COUNCIL).count(),
        "contractor_users": UserRole.objects.filter(role=UserRole.Role.CONTRACTOR).count(),
        "projects_total": Project.objects.count(),
        "bids_total": Bid.objects.count(),
        "pending_projects": Project.objects.filter(status=Project.Status.PENDING).count(),
    }

    recent_projects = Project.objects.select_related("created_by").order_by("-created_at")[:10]
    recent_bids = Bid.objects.select_related("project", "contractor").order_by("-created_at")[:10]

    return render(
        request,
        "rolesys/admin_panel/dashboard.html",
        {"stats": stats, "recent_projects": recent_projects, "recent_bids": recent_bids},
    )


# ---------------------------
# Admin Panel CRUD (Projects / Bids / Users)
# ---------------------------

def _redirect_back(request, fallback_url_name: str):
    """Redirect back to the referring page if possible, else to a named URL."""
    return redirect(request.META.get("HTTP_REFERER") or reverse(fallback_url_name))


@staff_required("rolesys:admin_panel_login")
def admin_panel_projects(request):
    projects = Project.objects.select_related("created_by").order_by("-created_at")

    q = (request.GET.get("q") or "").strip()
    status = (request.GET.get("status") or "").strip()

    if q:
        projects = projects.filter(
            Q(title__icontains=q)
            | Q(description__icontains=q)
            | Q(created_by__username__icontains=q)
        )

    if status:
        projects = projects.filter(status=status)

    return render(
        request,
        "rolesys/admin_panel/projects.html",
        {
            "projects": projects,
            "statuses": Project.Status.choices,
            "filters": {"q": q, "status": status},
        },
    )


@staff_required("rolesys:admin_panel_login")
def admin_panel_project_new(request):
    form = AdminProjectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        project = form.save()
        messages.success(request, f'Project "{project.title}" created.')
        return redirect("rolesys:admin_panel_projects")

    return render(
        request,
        "rolesys/admin_panel/project_form.html",
        {"form": form, "mode": "create"},
    )


@staff_required("rolesys:admin_panel_login")
def admin_panel_project_edit(request, id):
    project = get_object_or_404(Project, pk=id)
    form = AdminProjectForm(request.POST or None, instance=project)

    if request.method == "POST" and form.is_valid():
        project = form.save()
        messages.success(request, f'Project "{project.title}" updated.')
        return redirect("rolesys:admin_panel_projects")

    return render(
        request,
        "rolesys/admin_panel/project_form.html",
        {"form": form, "project": project, "mode": "edit"},
    )


@staff_required("rolesys:admin_panel_login")
def admin_panel_project_delete(request, id):
    project = get_object_or_404(Project, pk=id)

    if request.method == "POST":
        title = project.title
        project.delete()
        messages.warning(request, f'Project "{title}" deleted.')
        return redirect("rolesys:admin_panel_projects")

    return render(
        request,
        "rolesys/admin_panel/project_confirm_delete.html",
        {"project": project},
    )


@staff_required("rolesys:admin_panel_login")
def admin_panel_project_accept(request, id):
    project = get_object_or_404(Project, pk=id)
    project.status = Project.Status.ACCEPTED
    project.save(update_fields=["status", "updated_at"])
    messages.success(request, f'Project "{project.title}" accepted.')
    return _redirect_back(request, "rolesys:admin_panel_projects")


@staff_required("rolesys:admin_panel_login")
def admin_panel_project_reject(request, id):
    project = get_object_or_404(Project, pk=id)
    project.status = Project.Status.REJECTED
    project.save(update_fields=["status", "updated_at"])
    messages.warning(request, f'Project "{project.title}" rejected.')
    return _redirect_back(request, "rolesys:admin_panel_projects")


@staff_required("rolesys:admin_panel_login")
def admin_panel_bids(request):
    bids = Bid.objects.select_related("project", "contractor").order_by("-created_at")

    q = (request.GET.get("q") or "").strip()
    status = (request.GET.get("status") or "").strip()

    if q:
        bids = bids.filter(
            Q(project__title__icontains=q)
            | Q(contractor__username__icontains=q)
        )

    if status:
        bids = bids.filter(status=status)

    return render(
        request,
        "rolesys/admin_panel/bids.html",
        {
            "bids": bids,
            "statuses": Bid.Status.choices,
            "filters": {"q": q, "status": status},
        },
    )


def _validate_bid_acceptance(bid: Bid, form=None):
    """Enforce the same business rules for accepting bids as the Council portal.

    Returns True if the bid can be accepted, else False (and attaches errors/messages).
    """
    if bid.project.status != Project.Status.ACCEPTED:
        if form is not None:
            form.add_error("status", "You can only accept bids for ACCEPTED projects.")
        return False

    if Bid.objects.filter(project=bid.project, status=Bid.Status.ACCEPTED).exclude(pk=bid.pk).exists():
        if form is not None:
            form.add_error("status", "A bid has already been accepted for this project.")
        return False

    return True


@staff_required("rolesys:admin_panel_login")
def admin_panel_bid_new(request):
    form = AdminBidForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        bid = form.save(commit=False)

        if bid.status == Bid.Status.ACCEPTED and not _validate_bid_acceptance(bid, form=form):
            # Render form with errors.
            return render(request, "rolesys/admin_panel/bid_form.html", {"form": form, "mode": "create"})

        bid.full_clean()
        bid.save()

        if bid.status == Bid.Status.ACCEPTED:
            # Ensure a single winning bid per project
            Bid.objects.filter(project=bid.project).exclude(pk=bid.pk).update(status=Bid.Status.REJECTED)

        messages.success(request, "Bid created.")
        return redirect("rolesys:admin_panel_bids")

    return render(
        request,
        "rolesys/admin_panel/bid_form.html",
        {"form": form, "mode": "create"},
    )


@staff_required("rolesys:admin_panel_login")
def admin_panel_bid_edit(request, id):
    bid = get_object_or_404(Bid.objects.select_related("project", "contractor"), pk=id)
    form = AdminBidForm(request.POST or None, instance=bid)

    if request.method == "POST" and form.is_valid():
        bid = form.save(commit=False)

        if bid.status == Bid.Status.ACCEPTED and not _validate_bid_acceptance(bid, form=form):
            return render(
                request,
                "rolesys/admin_panel/bid_form.html",
                {"form": form, "bid": bid, "mode": "edit"},
            )

        bid.full_clean()
        bid.save()

        if bid.status == Bid.Status.ACCEPTED:
            Bid.objects.filter(project=bid.project).exclude(pk=bid.pk).update(status=Bid.Status.REJECTED)

        messages.success(request, "Bid updated.")
        return redirect("rolesys:admin_panel_bids")

    return render(
        request,
        "rolesys/admin_panel/bid_form.html",
        {"form": form, "bid": bid, "mode": "edit"},
    )


@staff_required("rolesys:admin_panel_login")
def admin_panel_bid_delete(request, id):
    bid = get_object_or_404(Bid.objects.select_related("project", "contractor"), pk=id)

    if request.method == "POST":
        bid.delete()
        messages.warning(request, "Bid deleted.")
        return redirect("rolesys:admin_panel_bids")

    return render(
        request,
        "rolesys/admin_panel/bid_confirm_delete.html",
        {"bid": bid},
    )


@staff_required("rolesys:admin_panel_login")
def admin_panel_bid_accept(request, id):
    bid = get_object_or_404(Bid.objects.select_related("project", "contractor"), pk=id)

    if not _validate_bid_acceptance(bid):
        messages.error(request, "Cannot accept this bid due to project status or an existing accepted bid.")
        return _redirect_back(request, "rolesys:admin_panel_bids")

    bid.status = Bid.Status.ACCEPTED
    bid.save(update_fields=["status"])
    Bid.objects.filter(project=bid.project).exclude(pk=bid.pk).update(status=Bid.Status.REJECTED)

    messages.success(
        request,
        f'Accepted bid of {bid.amount} from "{bid.contractor.username}" for project "{bid.project.title}". '
        "All other bids for this project were rejected."
    )
    return _redirect_back(request, "rolesys:admin_panel_bids")


@staff_required("rolesys:admin_panel_login")
def admin_panel_bid_reject(request, id):
    bid = get_object_or_404(Bid.objects.select_related("project", "contractor"), pk=id)
    bid.status = Bid.Status.REJECTED
    bid.save(update_fields=["status"])
    messages.warning(
        request,
        f'Rejected bid of {bid.amount} from "{bid.contractor.username}" for project "{bid.project.title}".'
    )
    return _redirect_back(request, "rolesys:admin_panel_bids")


@staff_required("rolesys:admin_panel_login")
def admin_panel_users(request):
    users = User.objects.select_related("user_role").order_by("username")

    q = (request.GET.get("q") or "").strip()
    if q:
        users = users.filter(
            Q(username__icontains=q)
            | Q(email__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
        )

    return render(
        request,
        "rolesys/admin_panel/users.html",
        {"users": users, "filters": {"q": q}},
    )


@staff_required("rolesys:admin_panel_login")
def admin_panel_user_new(request):
    form = AdminUserCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        messages.success(request, f'User "{user.username}" created.')
        return redirect("rolesys:admin_panel_users")

    return render(
        request,
        "rolesys/admin_panel/user_form.html",
        {"form": form, "mode": "create"},
    )


@staff_required("rolesys:admin_panel_login")
def admin_panel_user_edit(request, id):
    user_obj = get_object_or_404(User, pk=id)
    form = AdminUserUpdateForm(request.POST or None, instance=user_obj)

    if request.method == "POST" and form.is_valid():
        updated = form.save()
        messages.success(request, f'User "{updated.username}" updated.')
        return redirect("rolesys:admin_panel_users")

    return render(
        request,
        "rolesys/admin_panel/user_form.html",
        {"form": form, "user_obj": user_obj, "mode": "edit"},
    )


@staff_required("rolesys:admin_panel_login")
def admin_panel_user_delete(request, id):
    user_obj = get_object_or_404(User, pk=id)

    if request.method == "POST":
        if user_obj.pk == request.user.pk:
            messages.error(request, "You cannot delete the account you are currently logged in with.")
            return redirect("rolesys:admin_panel_users")

        username = user_obj.username
        user_obj.delete()
        messages.warning(request, f'User "{username}" deleted.')
        return redirect("rolesys:admin_panel_users")

    return render(
        request,
        "rolesys/admin_panel/user_confirm_delete.html",
        {"user_obj": user_obj},
    )
