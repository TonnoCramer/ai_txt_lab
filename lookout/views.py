from django.shortcuts import render


def home(request):
    return render(request, "lookout/home.html")


def experiment(request):
    return render(request, "lookout/experiment.html")


def analysis(request):
    return render(request, "lookout/analysis.html")


def visualisation(request):
    return render(request, "lookout/visualisation.html")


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
