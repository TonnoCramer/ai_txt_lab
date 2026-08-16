from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import render


def home(request):
    return render(request, "lookout/home.html")


def root_robots(request):
    robots_path = settings.BASE_DIR / "robots.txt"
    # Serve the project-root robots.txt without changing its contents.
    return HttpResponse(
        robots_path.read_text(encoding="utf-8"),
        content_type="text/plain",
    )


def root_llms(request):
    llms_path = settings.BASE_DIR / "llms.txt"
    return HttpResponse(
        llms_path.read_text(encoding="utf-8"),
        content_type="text/plain",
    )


def well_known_ai(request):
    ai_path = settings.BASE_DIR / ".well-known" / "ai.txt"
    return HttpResponse(
        ai_path.read_text(encoding="utf-8"),
        content_type="text/plain; charset=utf-8",
    )


def well_known_security(request):
    security_path = settings.BASE_DIR / ".well-known" / "security.txt"
    return HttpResponse(
        security_path.read_text(encoding="utf-8"),
        content_type="text/plain",
    )


def experiment(request):
    return render(request, "lookout/experiment.html")


def findings(request):
    return render(request, "lookout/findings.html")


def robots(request):
    return render(request, "lookout/robots.html")


def llms(request):
    return render(request, "lookout/llms.html")


def ai(request):
    return render(request, "lookout/ai.html")


def security(request):
    return render(request, "lookout/security.html")


def schema(request):
    return render(request, "lookout/schema.html")
