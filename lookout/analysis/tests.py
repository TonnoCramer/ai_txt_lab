import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from .bot_definitions import BOT_DEFINITIONS, classify_user_agent
from .database import ObservationDatabase
from .fetch_logs import (
    FILE_MARKER,
    LogRequest,
    fetch_matching_lines,
    is_compressed_log,
    is_on_or_after,
    parse_log_line,
    parse_since,
)
from .network_verification import (
    NOT_VERIFIED,
    VERIFIED,
    VERIFICATION_UNAVAILABLE,
    NetworkVerifier,
    ip_in_cidr_list,
    parse_cidr_list,
)


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_directory.name) / "observations.sqlite3"
        self.database = ObservationDatabase(self.database_path)

    def tearDown(self):
        self.temp_directory.cleanup()

    def make_request(self, path="/llms.txt", timestamp="01/Jan/2026:12:00:00 +0000"):
        return LogRequest(
            timestamp=timestamp,
            ip="192.0.2.10",
            method="GET",
            path=path,
            status="200",
            user_agent="GPTBot/1.0",
            provider="OpenAI",
            bot_name="GPTBot",
            category="training",
            verification="verified",
        )

    def test_database_creates_observations_table(self):
        connection = sqlite3.connect(self.database_path)
        try:
            table = connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'observations'"
            ).fetchone()
        finally:
            connection.close()

        self.assertEqual(table, ("observations",))

    def test_inserting_log_request(self):
        self.assertTrue(self.database.insert(self.make_request()))
        self.assertEqual(self.database.count(), 1)

    def test_inserting_same_log_request_twice_is_deduplicated(self):
        request = self.make_request()

        self.assertTrue(self.database.insert(request))
        self.assertFalse(self.database.insert(request))
        self.assertEqual(self.database.count(), 1)

    def test_multiple_different_requests_are_stored(self):
        self.assertTrue(self.database.insert(self.make_request("/robots.txt")))
        self.assertTrue(self.database.insert(self.make_request("/sitemap.xml")))

        self.assertEqual(self.database.count(), 2)


class FetchLogTests(unittest.TestCase):
    def make_request(self, timestamp="24/Aug/2026:00:00:00 +0000"):
        return parse_log_line(
            f'192.0.2.10 - - [{timestamp}] "GET /llms.txt HTTP/1.1" '
            '200 123 "-" "GPTBot/1.0"'
        )

    def test_identifies_compressed_and_uncompressed_logs(self):
        self.assertTrue(is_compressed_log("/var/log/nginx/access.log.2.gz"))
        self.assertFalse(is_compressed_log("/var/log/nginx/access.log.1"))
        self.assertFalse(is_compressed_log("/var/log/nginx/access.log"))

    def test_fetching_rotated_lines_removes_file_markers(self):
        stdout = Mock()
        stdout.read.return_value = (
            f"{FILE_MARKER}\n"
            '192.0.2.10 - - [24/Aug/2026:00:00:00 +0000] "GET /llms.txt HTTP/1.1" '
            '200 123 "-" "GPTBot/1.0"\n'
            f"{FILE_MARKER}\n"
            '192.0.2.11 - - [25/Aug/2026:00:00:00 +0000] "GET /robots.txt HTTP/1.1" '
            '200 123 "-" "GPTBot/1.0"\n'
        ).encode()
        stderr = Mock()
        stderr.read.return_value = b""
        client = Mock()
        client.exec_command.return_value = (None, stdout, stderr)

        lines, inspected_files = fetch_matching_lines(client)

        self.assertEqual(inspected_files, 2)
        self.assertEqual(len(lines.splitlines()), 2)
        self.assertIsNotNone(parse_log_line(lines.splitlines()[0]))

        command = client.exec_command.call_args.args[0]
        self.assertIn("for log_file in /var/log/nginx/access.log*", command)
        self.assertIn("zgrep", command)
        self.assertIn("grep", command)

    def test_since_filters_by_utc_date(self):
        before = self.make_request("23/Aug/2026:23:59:59 +0000")
        at_boundary = self.make_request("24/Aug/2026:00:00:00 +0000")

        self.assertFalse(is_on_or_after(before, parse_since("2026-08-24")))
        self.assertTrue(is_on_or_after(at_boundary, parse_since("2026-08-24")))
        self.assertEqual(parse_since("2026-08-24").isoformat(), "2026-08-24")

    def test_duplicate_retrospective_requests_remain_deduplicated(self):
        with tempfile.TemporaryDirectory() as directory:
            database = ObservationDatabase(Path(directory) / "observations.sqlite3")
            request = self.make_request()

            self.assertTrue(database.insert(request))
            self.assertFalse(database.insert(request))
            self.assertEqual(database.count(), 1)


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