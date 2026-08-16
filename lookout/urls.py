from django.urls import path

from . import views

app_name = "lookout"

urlpatterns = [
    path("", views.home, name="home"),
    path("robots.txt", views.root_robots, name="root-robots"),
    path("llms.txt", views.root_llms, name="root-llms"),
    path(".well-known/ai.txt", views.well_known_ai, name="well-known-ai"),
    path(".well-known/security.txt", views.well_known_security, name="well-known-security"),
    path("experiment/", views.experiment, name="experiment"),
    path("findings/", views.findings, name="findings"),
    path("resources/robots/", views.robots, name="resources-robots"),
    path("resources/llms/", views.llms, name="resources-llms"),
    path("resources/ai/", views.ai, name="resources-ai"),
    path("resources/security/", views.security, name="resources-security"),
    path("resources/schema/", views.schema, name="resources-schema"),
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
