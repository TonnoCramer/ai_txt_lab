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
        for route_name in ("analysis", "visualisation"):
            with self.subTest(route_name=route_name):
                response = self.client.get(reverse(f"lookout:{route_name}"))
                self.assertEqual(response.status_code, 200)

    def test_resource_pages_are_available(self):
        route_names = (
            "resource-robots",
            "resource-llms",
            "resource-ai",
            "resource-security",
            "resource-schema",
        )

        for route_name in route_names:
            with self.subTest(route_name=route_name):
                response = self.client.get(reverse(f"lookout:{route_name}"))
                self.assertEqual(response.status_code, 200)
