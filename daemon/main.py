import subprocess
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from config import BRIDGE_TOKEN
from detector import looks_like_secret, match_fast_path, domain_to_project_slug
from classifier import classify_with_ollama
from vault import save_secret

app = FastAPI(title="Keychain Vault Local Daemon")


class CapturePayload(BaseModel):
    secret: str
    url: str
    title: str = ""
    dom_context: str = ""
    timestamp: int = 0


@app.post("/capture")
async def capture_secret(payload: CapturePayload, authorization: str = Header(default="")):
    if authorization != f"Bearer {BRIDGE_TOKEN}":
        raise HTTPException(status_code=401, detail="Invalid bridge token")

    secret = payload.secret.strip()
    if not looks_like_secret(secret):
        return {"status": "ignored", "reason": "low_entropy_or_plain_text"}

    meta = match_fast_path(secret)
    if not meta:
        meta = await classify_with_ollama(secret, payload.url, payload.title, payload.dom_context)

    project_group = domain_to_project_slug(payload.url)
    result = save_secret(project_group, meta, secret, payload.url)

    if result.get("status") == "saved":
        try:
            subprocess.Popen([
                "notify-send",
                "Secret Encrypted & Saved",
                f"{result['env_var']} ({result['project_group']})",
            ])
        except FileNotFoundError:
            pass

    return result
