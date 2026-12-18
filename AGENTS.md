# Keychain Vault (Open-Source Core) — Agent Guide

MIT-licensed, local-first developer credential capture & encrypted vault. Self-contained and free of proprietary licensing, telemetry, or commercial UI code; exposes a local REST API (`127.0.0.1:49152`) and Python module interface for downstream frontends.

## Directory Map

| Path | Responsibility |
| --- | --- |
| `extension/` | Manifest V3 Chrome extension (`manifest.json`, `content.js`, `background.js`) capturing copied secrets + DOM context to `127.0.0.1:49152/capture`. |
| `daemon/` | Python FastAPI local daemon (`main.py`), SQLCipher vault & portable backups (`vault.py`), keyring/path config (`config.py`), entropy + regex fast-path (`detector.py`), local Ollama classifier (`classifier.py`), and Typer CLI (`cli.py`). |
| `systemd/` | User service unit (`keychain-vault.service`) running `uvicorn main:app` on `127.0.0.1:49152`. |
| `ROADMAP.md` | Phased engineering plan (Phases 1–3). |

## Environment Setup

```bash
# System dependencies (Debian/Ubuntu)
sudo apt install -y libsqlcipher-dev libnotify-bin

# Python daemon & CLI
cd daemon
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run daemon locally
uvicorn main:app --host 127.0.0.1 --port 49152

# Run CLI
python cli.py --help
```

Chrome extension: open `chrome://extensions`, enable **Developer mode**, click **Load unpacked**, and select `extension/`. No JS build step is required.

## Strict Security Invariants

Treat every rule below as a hard invariant on every change:

1. **Redacted-only classification**: Always pass secrets through `detector.redact_secret()` and strip raw secret substrings from `dom_context` before calling Ollama (`classifier.py`). Never send unredacted secrets to Ollama or any external network.
2. **Loopback-only binding**: Bind the FastAPI daemon strictly to `127.0.0.1` (default port `49152`) and require `Authorization: Bearer <BRIDGE_TOKEN>` on authenticated routes. Never bind to `0.0.0.0`.
3. **Filesystem permissions**: Enforce `0o700` on `~/.local/share/keychain-vault` and `0o600` on `vault.db`, temporary snapshot DBs, `.kvbackup` archives, and `bridge.token`.
4. **Keyring-only master key**: Retrieve and store the SQLCipher master key via `secretstorage` (`config.get_or_create_master_key()`), with `VAULT_MASTER_KEY` allowed only for headless/testing overrides. Never write plaintext master keys to disk.

## Open-Core API Contract

Downstream UI wrappers (including commercial desktop apps) consume this repository as an upstream dependency via its HTTP API and Python modules:

- **HTTP endpoints (`daemon/main.py`)**: Keep existing routes, request/response shapes, and status codes backwards-compatible. Document every new or modified endpoint and Pydantic model.
- **Database schema (`daemon/vault.py`)**: Keep `secrets` table columns additive and backwards-compatible; provide safe in-place migrations if adding columns.
- **License boundary**: Keep this repository 100% MIT open-source. Proprietary licensing, telemetry, and commercial UI code belong in external wrappers, never here.

## Coding Conventions

- **Python**: Use modern type hints (`dict[str, str]`, `dict | None`, `Path`), Pydantic `BaseModel` schemas for FastAPI payloads/responses, and Typer commands/options in `daemon/cli.py`.
- **Dependencies**: Maintain zero external cloud dependencies; all detection, classification, storage, and backup/restore must operate 100% locally.
- **Resource cleanup**: Close SQLCipher connections in `try`/`finally` blocks and quote SQLite `PRAGMA` literals safely (`_sql_literal`).
