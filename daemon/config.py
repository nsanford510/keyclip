import os
import secrets
from pathlib import Path
import secretstorage

APP_DIR = Path.home() / ".local" / "share" / "keychain-vault"
APP_DIR.mkdir(parents=True, exist_ok=True)
os.chmod(APP_DIR, 0o700)

DB_PATH = APP_DIR / "vault.db"
BRIDGE_TOKEN = os.getenv("VAULT_BRIDGE_TOKEN", "local-dev-bridge-secret-change-me")

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434/api/chat")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")


def get_or_create_master_key() -> str:
    """Retrieves the SQLCipher master key from the Linux desktop keyring, or generates one on first run."""
    if env_key := os.getenv("VAULT_MASTER_KEY"):
        return env_key

    bus = secretstorage.dbus_init()
    collection = secretstorage.get_default_collection(bus)
    if collection.is_locked():
        collection.unlock()

    attributes = {"application": "keychain-vault", "type": "master_key"}
    items = list(collection.search_items(attributes))
    if items:
        return items[0].get_secret().decode("utf-8")

    new_key = secrets.token_hex(32)
    collection.create_item(
        "Keychain Vault Master Key",
        attributes,
        new_key.encode("utf-8"),
        replace=True,
    )
    return new_key
