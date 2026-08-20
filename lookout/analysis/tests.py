import unittest

from .bot_definitions import BOT_DEFINITIONS, classify_user_agent
from .network_verification import (
    NOT_VERIFIED,
    VERIFIED,
    VERIFICATION_UNAVAILABLE,
    NetworkVerifier,
    ip_in_cidr_list,
    parse_cidr_list,
)


class NetworkVerificationTests(unittest.TestCase):
    def test_google_markers_are_classified_without_google_extended(self):
        self.assertEqual(classify_user_agent("Googlebot/2.1").category, "search")
        self.assertEqual(classify_user_agent("compatible; GoogleOther").category, "other_crawl")
        self.assertEqual(classify_user_agent("Google-Agent").category, "user_retrieval")
        self.assertIsNone(classify_user_agent("Google-Extended"))
        self.assertNotIn("Google-Extended", [definition.name for definition in BOT_DEFINITIONS])

    def test_google_sources_are_class_specific(self):
        calls = []

        def fetch(url):
            calls.append(url)
            return {"prefixes": [{"ipv4Prefix": "192.0.2.0/24"}]}

        verifier = NetworkVerifier(fetch)

        self.assertEqual(verifier.verify("Google", "Googlebot", "192.0.2.10").status, VERIFIED)
        self.assertEqual(verifier.verify("Google", "Google-Agent", "192.0.2.10").status, VERIFIED)
        self.assertEqual(calls, [
            "https://developers.google.com/static/crawling/ipranges/common-crawlers.json",
            "https://developers.google.com/static/crawling/ipranges/user-triggered-agents.json",
        ])

    def test_bingbot_uses_forward_confirmed_reverse_dns(self):
        reverse_calls = []
        forward_calls = []

        def reverse(address):
            reverse_calls.append(address)
            return "msnbot-192-0-2-10.search.msn.com"

        def forward(hostname):
            forward_calls.append(hostname)
            return ("192.0.2.10",)

        verifier = NetworkVerifier(reverse_dns=reverse, forward_dns=forward)

        self.assertEqual(verifier.verify("Microsoft", "bingbot", "192.0.2.10").status, VERIFIED)
        self.assertEqual(verifier.verify("Microsoft", "bingbot", "192.0.2.10").status, VERIFIED)
        self.assertEqual(reverse_calls, ["192.0.2.10"])
        self.assertEqual(forward_calls, ["msnbot-192-0-2-10.search.msn.com"])

    def test_bingbot_dns_failure_is_unavailable(self):
        verifier = NetworkVerifier(reverse_dns=lambda address: (_ for _ in ()).throw(OSError("offline")))

        self.assertEqual(
            verifier.verify("Microsoft", "bingbot", "192.0.2.10").status,
            VERIFICATION_UNAVAILABLE,
        )

    def test_mistral_markers_have_distinct_categories(self):
        categories = {
            definition.name: definition.category
            for definition in BOT_DEFINITIONS
            if definition.provider == "Mistral"
        }
        self.assertEqual(categories, {
            "MistralAI-Training": "training",
            "MistralAI-Index": "search",
            "MistralAI-User": "user_retrieval",
        })

        verifier = NetworkVerifier(lambda url: self.fail("Mistral must not fetch an invented source"))
        for bot_name in categories:
            with self.subTest(bot_name=bot_name):
                self.assertEqual(
                    verifier.verify("Mistral", bot_name, "192.0.2.10").status,
                    VERIFICATION_UNAVAILABLE,
                )

    def test_parse_cidr_list_supports_ipv4_and_ipv6(self):
        networks = parse_cidr_list(
            {"prefixes": [{"ipv4Prefix": "192.0.2.0/24"}, {"ipv6Prefix": "2001:db8::/32"}]}
        )

        self.assertEqual(len(networks), 2)
        self.assertTrue(ip_in_cidr_list("192.0.2.10", networks))
        self.assertTrue(ip_in_cidr_list("2001:db8::10", networks))
        self.assertFalse(ip_in_cidr_list("198.51.100.10", networks))

    def test_network_verifier_checks_bot_specific_sources_once(self):
        calls = []

        def fetch(url):
            calls.append(url)
            return {"prefixes": [{"ipv4Prefix": "192.0.2.0/24"}]}

        verifier = NetworkVerifier(fetch)

        self.assertEqual(verifier.verify("OpenAI", "GPTBot", "192.0.2.10").status, VERIFIED)
        self.assertEqual(verifier.verify("OpenAI", "GPTBot", "198.51.100.10").status, NOT_VERIFIED)
        self.assertEqual(len(calls), 1)

    def test_provider_bot_sources_are_not_combined(self):
        calls = []

        def fetch(url):
            calls.append(url)
            return {"prefixes": [{"ipv4Prefix": "192.0.2.0/24"}]}

        verifier = NetworkVerifier(fetch)

        verifier.verify("OpenAI", "OAI-SearchBot", "192.0.2.10")
        verifier.verify("Perplexity", "PerplexityBot", "192.0.2.10")

        self.assertEqual(calls, [
            "https://openai.com/searchbot.json",
            "https://www.perplexity.com/perplexitybot.json",
        ])

    def test_anthropic_is_unavailable_without_published_ranges(self):
        verifier = NetworkVerifier(lambda url: self.fail("Anthropic source must not be fetched"))

        result = verifier.verify("Anthropic", "ClaudeBot", "192.0.2.10")

        self.assertEqual(result.status, VERIFICATION_UNAVAILABLE)

    def test_source_failure_is_unavailable(self):
        verifier = NetworkVerifier(lambda url: (_ for _ in ()).throw(OSError("offline")))

        result = verifier.verify("Perplexity", "PerplexityBot", "192.0.2.10")

        self.assertEqual(result.status, VERIFICATION_UNAVAILABLE)

    def test_cidr_parser_rejects_empty_sources(self):
        with self.assertRaises(ValueError):
            parse_cidr_list({"prefixes": [{"ipv4Prefix": "not-a-network"}]})