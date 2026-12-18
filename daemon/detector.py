import math
import re
from urllib.parse import urlparse

KNOWN_PREFIXES = [
    (r"^sk_live_[0-9a-zA-Z]{16,}", "Stripe", "STRIPE_SECRET_KEY", "secret_key", "production"),
    (r"^sk_test_[0-9a-zA-Z]{16,}", "Stripe", "STRIPE_TEST_SECRET_KEY", "secret_key", "test"),
    (r"^pk_live_[0-9a-zA-Z]{16,}", "Stripe", "STRIPE_PUBLISHABLE_KEY", "public_key", "production"),
    (r"^ghp_[0-9a-zA-Z]{30,}", "GitHub", "GITHUB_TOKEN", "personal_access_token", "production"),
    (r"^AKIA[0-9A-Z]{16}$", "AWS", "AWS_ACCESS_KEY_ID", "access_key", "production"),
    (r"^xoxb-[0-9A-Za-z\-]+", "Slack", "SLACK_BOT_TOKEN", "bot_token", "production"),
    (r"^sk-ant-[0-9A-Za-z\-_]+", "Anthropic", "ANTHROPIC_API_KEY", "api_key", "production"),
    (r"^sk-proj-[0-9A-Za-z\-_]+", "OpenAI", "OPENAI_API_KEY", "api_key", "production"),
]


def shannon_entropy(data: str) -> float:
    if not data:
        return 0.0
    entropy = 0.0
    for char in set(data):
        p_x = data.count(char) / len(data)
        entropy -= p_x * math.log2(p_x)
    return entropy


def looks_like_secret(text: str) -> bool:
    if " " in text or "\n" in text:
        return False
    for pattern, *_ in KNOWN_PREFIXES:
        if re.match(pattern, text):
            return True
    return len(text) >= 20 and shannon_entropy(text) >= 3.5


def match_fast_path(secret: str) -> dict | None:
    for pattern, provider, env_var, secret_type, env in KNOWN_PREFIXES:
        if re.match(pattern, secret):
            return {
                "provider": provider,
                "suggested_env_var": env_var,
                "secret_type": secret_type,
                "environment": env,
                "source": "regex_fast_path",
            }
    return None


def redact_secret(secret: str) -> str:
    if len(secret) <= 8:
        return "****"
    return f"{secret[:4]}...**** (length: {len(secret)})"


def domain_to_project_slug(url: str) -> str:
    host = urlparse(url).hostname or "unknown"
    parts = host.replace("dashboard.", "").replace("console.", "").split(".")
    return parts[-2] if len(parts) >= 2 else host
