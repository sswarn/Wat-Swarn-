
from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    # Public site (read-only): clean URLs like /projects/ and /contractors/...
    path("", include("supply_chain.urls")),
    path("", include("rolesys.urls")),
    # Admin CRUD
    path("admin/", admin.site.urls),
]