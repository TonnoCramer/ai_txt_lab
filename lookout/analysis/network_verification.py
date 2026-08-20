"""Verify classified bot IPs against official provider network sources."""

from dataclasses import dataclass
import ipaddress
import json
import socket
from typing import Callable
from urllib.request import Request, urlopen


VERIFIED = "verified"
NOT_VERIFIED = "not_verified"
VERIFICATION_UNAVAILABLE = "verification_unavailable"

SOURCE_URLS = {
    "GPTBot": "https://openai.com/gptbot.json",
    "OAI-SearchBot": "https://openai.com/searchbot.json",
    "ChatGPT-User": "https://openai.com/chatgpt-user.json",
    "PerplexityBot": "https://www.perplexity.com/perplexitybot.json",
    "Perplexity-User": "https://www.perplexity.com/perplexity-user.json",
    "Googlebot": "https://developers.google.com/static/crawling/ipranges/common-crawlers.json",
    "GoogleOther": "https://developers.google.com/static/crawling/ipranges/common-crawlers.json",
    "Google-Agent": "https://developers.google.com/static/crawling/ipranges/user-triggered-agents.json",
    "bingbot": "https://www.bing.com/toolbox/bingbot.json",
}

BING_DOMAIN_SUFFIX = ".search.msn.com"


@dataclass(frozen=True)
class VerificationResult:
    status: str
    source: str | None = None


def parse_cidr_list(payload: object) -> tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]:
    """Parse provider JSON prefixes into IPv4/IPv6 networks."""
    if not isinstance(payload, dict) or not isinstance(payload.get("prefixes"), list):
        raise ValueError("network source does not contain a prefixes list")

    networks = []
    for prefix in payload["prefixes"]:
        if not isinstance(prefix, dict):
            continue
        value = prefix.get("ipv4Prefix") or prefix.get("ipv6Prefix")
        if isinstance(value, str):
            try:
                networks.append(ipaddress.ip_network(value, strict=False))
            except ValueError:
                continue
    if not networks:
        raise ValueError("network source contains no valid CIDR prefixes")
    return tuple(networks)


def ip_in_cidr_list(
    address: str,
    networks: tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...],
) -> bool:
    """Return whether an IPv4 or IPv6 address belongs to a supplied range."""
    try:
        parsed_address = ipaddress.ip_address(address)
    except ValueError:
        return False
    return any(parsed_address in network for network in networks)


def _default_reverse_dns(address: str) -> str:
    return socket.gethostbyaddr(address)[0]


def _default_forward_dns(hostname: str) -> tuple[str, ...]:
    return tuple({result[4][0] for result in socket.getaddrinfo(hostname, None)})


class NetworkVerifier:
    """Load each configured official source once and reuse its ranges."""

    def __init__(
        self,
        fetch_json: Callable[[str], object] | None = None,
        reverse_dns: Callable[[str], str] | None = None,
        forward_dns: Callable[[str], tuple[str, ...]] | None = None,
    ) -> None:
        self._fetch_json = fetch_json or fetch_official_json
        self._reverse_dns = reverse_dns or _default_reverse_dns
        self._forward_dns = forward_dns or _default_forward_dns
        self._ranges: dict[str, tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...] | None] = {}
        self._dns_results: dict[str, VerificationResult] = {}

    def verify(self, provider: str, bot_name: str, address: str) -> VerificationResult:
        if provider == "Anthropic":
            # Official guidance (https://platform.claude.com/docs/en/docs/about-claude/crawler)
            # says Anthropic uses service-provider IPs and does not publish stable ranges.
            return VerificationResult(VERIFICATION_UNAVAILABLE, "anthropic-crawler-docs")

        if provider == "Mistral":
            # Current official Mistral documentation (https://docs.mistral.ai/llms.txt)
            # names no supported crawler IP ranges or DNS verification mechanism.
            return VerificationResult(VERIFICATION_UNAVAILABLE, "mistral-network-source-unavailable")

        if provider == "Microsoft" and bot_name == "bingbot":
            return self._verify_bingbot(address)

        source_url = SOURCE_URLS.get(bot_name)
        if source_url is None:
            return VerificationResult(VERIFICATION_UNAVAILABLE)

        if bot_name not in self._ranges:
            try:
                self._ranges[bot_name] = parse_cidr_list(self._fetch_json(source_url))
            except (OSError, UnicodeError, ValueError, TypeError, json.JSONDecodeError):
                self._ranges[bot_name] = None

        networks = self._ranges[bot_name]
        if networks is None:
            return VerificationResult(VERIFICATION_UNAVAILABLE, source_url)
        status = VERIFIED if ip_in_cidr_list(address, networks) else NOT_VERIFIED
        return VerificationResult(status, source_url)

    def _verify_bingbot(self, address: str) -> VerificationResult:
        cached = self._dns_results.get(address)
        if cached is not None:
            return cached

        try:
            hostname = self._reverse_dns(address).rstrip(".").lower()
            if not hostname.endswith(BING_DOMAIN_SUFFIX):
                result = VerificationResult(NOT_VERIFIED, "bingbot-forward-confirmed-reverse-dns")
            else:
                forward_addresses = self._forward_dns(hostname)
                result = VerificationResult(
                    VERIFIED if address in forward_addresses else NOT_VERIFIED,
                    "bingbot-forward-confirmed-reverse-dns",
                )
        except (OSError, socket.gaierror, ValueError):
            result = VerificationResult(
                VERIFICATION_UNAVAILABLE,
                "bingbot-forward-confirmed-reverse-dns",
            )
        self._dns_results[address] = result
        return result


def fetch_official_json(url: str) -> object:
    """Fetch a provider-published JSON network file over HTTPS."""
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "site2ai"})
    with urlopen(request, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))