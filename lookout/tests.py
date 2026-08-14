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
