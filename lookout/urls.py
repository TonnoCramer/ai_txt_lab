from django.urls import path

from . import views

app_name = "lookout"

urlpatterns = [
    path("", views.home, name="home"),
    path("analysis/", views.analysis, name="analysis"),
    path("visualisation/", views.visualisation, name="visualisation"),
    path(
        "resources/robots.txt/",
        views.robots,
        name="resource-robots",
    ),
    path(
        "resources/llms.txt/",
        views.llms,
        name="resource-llms",
    ),
    path(
        "resources/ai.txt/",
        views.ai,
        name="resource-ai",
    ),
    path(
        "resources/security.txt/",
        views.security,
        name="resource-security",
    ),
    path(
        "resources/schema.org/",
        views.schema,
        name="resource-schema",
    ),
]
