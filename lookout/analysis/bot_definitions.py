"""Officially documented observable User-Agent markers."""

from dataclasses import dataclass


@dataclass(frozen=True)
class BotDefinition:
    provider: str
    name: str
    category: str


BOT_DEFINITIONS = (
    BotDefinition("OpenAI", "GPTBot", "training"),
    BotDefinition("OpenAI", "OAI-SearchBot", "search"),
    BotDefinition("OpenAI", "ChatGPT-User", "user_retrieval"),
    BotDefinition("Anthropic", "ClaudeBot", "training"),
    BotDefinition("Anthropic", "Claude-SearchBot", "search"),
    BotDefinition("Anthropic", "Claude-User", "user_retrieval"),
    BotDefinition("Perplexity", "PerplexityBot", "search"),
    BotDefinition("Perplexity", "Perplexity-User", "user_retrieval"),
    BotDefinition("Google", "Googlebot", "search"),
    BotDefinition("Google", "GoogleOther", "other_crawl"),
    BotDefinition("Google", "Google-Agent", "user_retrieval"),
    # Google-Extended is a robots.txt policy token, not an HTTP User-Agent.
    BotDefinition("Microsoft", "bingbot", "search"),
    BotDefinition("Mistral", "MistralAI-Training", "training"),
    BotDefinition("Mistral", "MistralAI-Index", "search"),
    BotDefinition("Mistral", "MistralAI-User", "user_retrieval"),
)


def classify_user_agent(user_agent: str) -> BotDefinition | None:
    """Return the first configured match, or None for an unknown agent."""
    for definition in BOT_DEFINITIONS:
        if definition.name in user_agent:
            return definition
    return None