from django.apps import apps
from django.test import SimpleTestCase
from django.urls import reverse


class ProjectSetupTests(SimpleTestCase):
    def test_lookout_app_is_registered(self):
        self.assertTrue(apps.is_installed("lookout"))

    def test_homepage_uses_home_template(self):
        response = self.client.get(reverse("lookout:home"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "lookout/home.html")

    def test_project_pages_are_available(self):
        response = self.client.get(reverse("lookout:findings"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "lookout/findings.html")
        self.assertContains(response, "Data collection is scheduled to begin on 24 August 2026.")
        self.assertContains(response, "approximately 14 days")
        self.assertContains(response, "This is an initial observation period")

    def test_messenger_pages_are_available(self):
        route_names = (
            "messenger-robots",
            "messenger-llms",
            "messenger-ai",
            "messenger-security",
            "messenger-schema",
        )

        for route_name in route_names:
            with self.subTest(route_name=route_name):
                response = self.client.get(reverse(f"lookout:{route_name}"))
                self.assertEqual(response.status_code, 200)

    def test_legacy_resource_pages_are_not_available(self):
        paths = (
            "/resources/robots/",
            "/resources/llms/",
            "/resources/ai/",
            "/resources/security/",
            "/resources/schema/",
        )

        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)

    def test_root_robots_txt_is_served(self):
        response = self.client.get("/robots.txt")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/plain")
        self.assertContains(response, "User-agent: Googlebot")

    def test_root_llms_txt_is_served(self):
        response = self.client.get("/llms.txt")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/plain")
        self.assertContains(response, "DYRM-LLMS-7K3M9Q")
        self.assertContains(
            response,
            "The copper lighthouse watches the violet river at midnight.",
        )

    def test_well_known_ai_txt_is_served(self):
        response = self.client.get("/.well-known/ai.txt")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("text/plain"))
        self.assertContains(response, "Site-Name: Do You Read Me?")
        self.assertContains(response, "DYRM-AI-WK-4N8Q2P")
        self.assertContains(
            response,
            "The silver compass points toward the silent orchard.",
        )

    def test_well_known_security_txt_is_served(self):
        response = self.client.get("/.well-known/security.txt")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("text/plain"))
        self.assertContains(
            response,
            "Contact: mailto:security.evolve963@passinbox.com",
        )
        self.assertContains(response, "Expires:")
        self.assertContains(response, "Preferred-Languages: en, nl")

    def test_homepage_contains_website_schema_jsonld(self):
        response = self.client.get(reverse("lookout:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "application/ld+json")
        self.assertContains(response, "DYRM-SCHEMA-WEB-5P8R2N")
        self.assertContains(response, '"@type": "WebSite"')

    def test_experiment_page_contains_research_project_schema_jsonld(self):
        response = self.client.get(reverse("lookout:experiment"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "DYRM-SCHEMA-EXP-7Q4M9K")
        self.assertContains(
            response,
            "The amber observatory records the quiet signal before dawn.",
        )
        self.assertContains(response, '"@type": "ResearchProject"')

    def test_sitemap_is_served(self):
        response = self.client.get("/sitemap.xml")

        self.assertEqual(response.status_code, 200)
        self.assertIn("application/xml", response["Content-Type"])
        self.assertContains(response, "/")
        self.assertContains(response, "/experiment/")
        self.assertContains(response, "/messengers/llms.txt/")
        self.assertNotContains(response, "/resources/")
        self.assertNotContains(response, "<loc>http://testserver/llms.txt</loc>")
        self.assertNotContains(response, "/.well-known/ai.txt")
