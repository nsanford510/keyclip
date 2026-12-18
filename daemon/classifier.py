import json
import httpx
from config import OLLAMA_URL, OLLAMA_MODEL
from detector import redact_secret, domain_to_project_slug

SYSTEM_PROMPT = """
You classify redacted developer credentials copied from a browser.
Return ONLY valid JSON with these exact keys:
- "provider": string (e.g., "Twilio", "Supabase", "Google Cloud", "Custom")
- "suggested_env_var": string in SCREAMING_SNAKE_CASE (e.g., "TWILIO_CLIENT_SECRET")
- "secret_type": string ("api_key", "client_id", "client_secret", "jwt", "webhook_secret", "token")
- "environment": string ("production", "staging", "development", or "unknown")
"""


async def classify_with_ollama(secret: str, url: str, title: str, dom_context: str) -> dict:
    redacted = redact_secret(secret)
    safe_dom = dom_context.replace(secret, "[REDACTED]")

    user_prompt = (
        f"URL: {url}\n"
        f"Page Title: {title}\n"
        f"Redacted Value: {redacted}\n"
        f"Surrounding DOM Text: {safe_dom}"
    )

    payload = {
        "model": OLLAMA_MODEL,
        "format": "json",
        "stream": False,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT.strip()},
            {"role": "user", "content": user_prompt},
        ],
    }

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(OLLAMA_URL, json=payload)
            resp.raise_for_status()
            data = json.loads(resp.json()["message"]["content"])
            data["source"] = "ollama"
            return data
    except Exception:
        slug = domain_to_project_slug(url).upper()
        return {
            "provider": slug.capitalize(),
            "suggested_env_var": f"{slug}_API_KEY",
            "secret_type": "unknown",
            "environment": "unknown",
            "source": "fallback",
        }
