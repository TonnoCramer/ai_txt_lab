from django.urls import path

from . import views

app_name = "lookout"

urlpatterns = [
    path("", views.home, name="home"),
    path("experiment/", views.experiment, name="experiment"),
    path("analysis/", views.analysis, name="analysis"),
    path("visualisation/", views.visualisation, name="visualisation"),
    path(
        "messengers/robots.txt/",
        views.robots,
        name="messenger-robots",
    ),
    path(
        "messengers/llms.txt/",
        views.llms,
        name="messenger-llms",
    ),
    path(
        "messengers/ai.txt/",
        views.ai,
        name="messenger-ai",
    ),
    path(
        "messengers/security.txt/",
        views.security,
        name="messenger-security",
    ),
    path(
        "messengers/schema.org/",
        views.schema,
        name="messenger-schema",
    ),
]
