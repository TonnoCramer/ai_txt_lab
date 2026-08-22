from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class StaticSitemap(Sitemap):
    
    def items(self):
        return [
            "home",
            "experiment",
            "messenger-robots",
            "messenger-llms",
            "messenger-ai",
            "messenger-security",
            "messenger-schema",
        ]

    def location(self, item):
        return reverse(f"lookout:{item}")
