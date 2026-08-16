from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class StaticSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return [
            "home",
            "experiment",
            "resources-robots",
            "resources-llms",
            "resources-ai",
            "resources-security",
            "resources-schema",
        ]

    def location(self, item):
        return reverse(f"lookout:{item}")
