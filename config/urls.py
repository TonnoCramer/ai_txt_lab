from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from lookout.sitemaps import StaticSitemap

urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "sitemap.xml",
        sitemap,
        {"sitemaps": {"static": StaticSitemap}},
        name="django.contrib.sitemaps.views.sitemap",
    ),
    path("", include("lookout.urls")),
]
