from django.urls import path

from . import views

app_name = "rolesys"

urlpatterns = [
    # Council
    path("council/login/", views.council_login, name="council_login"),
    path("council/logout/", views.council_logout, name="council_logout"),
    path("council/dashboard/", views.council_dashboard, name="council_dashboard"),
    path("council/projects/new/", views.council_project_new, name="council_project_new"),
    path("council/projects/", views.council_projects, name="council_projects"),
    path("council/projects/<int:id>/accept/", views.council_project_accept, name="council_project_accept"),
    path("council/projects/<int:id>/reject/", views.council_project_reject, name="council_project_reject"),
    path("council/projects/<int:id>/bids/", views.council_project_bids, name="council_project_bids"),
    path("council/bids/", views.council_bids, name="council_bids"),
    path("council/bids/<int:id>/accept/", views.council_bid_accept, name="council_bid_accept"),
    path("council/bids/<int:id>/reject/", views.council_bid_reject, name="council_bid_reject"),

    # Contractor
    path("contractor/login/", views.contractor_login, name="contractor_login"),
    path("contractor/logout/", views.contractor_logout, name="contractor_logout"),
    path("contractor/dashboard/", views.contractor_dashboard, name="contractor_dashboard"),
    path("contractor/projects/", views.contractor_projects, name="contractor_projects"),
    path("contractor/projects/<int:id>/bid/", views.contractor_project_bid, name="contractor_project_bid"),
    path("contractor/bids/", views.contractor_bids, name="contractor_bids"),

    # Extra admin UI
    path("admin-panel/login/", views.admin_panel_login, name="admin_panel_login"),
    path("admin-panel/logout/", views.admin_panel_logout, name="admin_panel_logout"),
    path("admin-panel/dashboard/", views.admin_panel_dashboard, name="admin_panel_dashboard"),

    # Admin Panel CRUD
    path("admin-panel/projects/", views.admin_panel_projects, name="admin_panel_projects"),
    path("admin-panel/projects/new/", views.admin_panel_project_new, name="admin_panel_project_new"),
    path("admin-panel/projects/<int:id>/edit/", views.admin_panel_project_edit, name="admin_panel_project_edit"),
    path("admin-panel/projects/<int:id>/delete/", views.admin_panel_project_delete, name="admin_panel_project_delete"),
    path("admin-panel/projects/<int:id>/accept/", views.admin_panel_project_accept, name="admin_panel_project_accept"),
    path("admin-panel/projects/<int:id>/reject/", views.admin_panel_project_reject, name="admin_panel_project_reject"),

    path("admin-panel/bids/", views.admin_panel_bids, name="admin_panel_bids"),
    path("admin-panel/bids/new/", views.admin_panel_bid_new, name="admin_panel_bid_new"),
    path("admin-panel/bids/<int:id>/edit/", views.admin_panel_bid_edit, name="admin_panel_bid_edit"),
    path("admin-panel/bids/<int:id>/delete/", views.admin_panel_bid_delete, name="admin_panel_bid_delete"),
    path("admin-panel/bids/<int:id>/accept/", views.admin_panel_bid_accept, name="admin_panel_bid_accept"),
    path("admin-panel/bids/<int:id>/reject/", views.admin_panel_bid_reject, name="admin_panel_bid_reject"),

    path("admin-panel/users/", views.admin_panel_users, name="admin_panel_users"),
    path("admin-panel/users/new/", views.admin_panel_user_new, name="admin_panel_user_new"),
    path("admin-panel/users/<int:id>/edit/", views.admin_panel_user_edit, name="admin_panel_user_edit"),
    path("admin-panel/users/<int:id>/delete/", views.admin_panel_user_delete, name="admin_panel_user_delete"),
]
