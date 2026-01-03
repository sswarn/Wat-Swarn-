"""URL configuration for the supply_chain app.

Clean, memorable URLs (assessment requirement):
* /projects/
* /projects/<slug>/
* /contractors/<id>/
"""

from django.urls import path

from . import views

app_name = "supply_chain"

urlpatterns = [
    path("", views.DashboardView.as_view(), name="dashboard"),
    path("projects/", views.ProjectListView.as_view(), name="project_list"),
    path("projects/<slug:slug>/", views.ProjectDetailView.as_view(), name="project_detail"),
    path("contractors/", views.ContractorListView.as_view(), name="contractor_list"),
    path("contractors/<int:pk>/", views.ContractorDetailView.as_view(), name="contractor_detail"),
    path("councils/", views.CouncilListView.as_view(), name="council_list"),
    path("councils/<slug:slug>/", views.CouncilDetailView.as_view(), name="council_detail"),
]
