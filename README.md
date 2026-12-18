# Keychain Vault

Local-first developer credential capture & encrypted vault for Linux.

- **Chrome Extension (Manifest V3):** Captures copied secrets and surrounding DOM context, sending them strictly to `127.0.0.1:49152`.
- **Local Daemon (FastAPI):** Filters high-entropy strings, runs a 0ms regex fast-path for known prefixes, redacts values before calling local Ollama (`llama3.2:3b`), and encrypts records in SQLCipher.
- **Linux Keyring Integration:** Stores the SQLCipher master key inside your desktop keyring (`secretstorage` / GNOME Keyring / KWallet) and locks `~/.local/share/keychain-vault/vault.db` to `0600`.
- **CLI (`cli.py`):** List secrets, inject them directly into child processes in memory (`run`), and create/restore passphrase-encrypted `.kvbackup` snapshots.

## Quick Start

1. Pull a fast local model in Ollama:
   ```bash
   ollama pull llama3.2:3b
   ```

2. Install system dependencies (Debian/Ubuntu) and Python packages:
   ```bash
   sudo apt install -y libsqlcipher-dev libnotify-bin
   cd daemon
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Start the daemon (or install `systemd/keychain-vault.service`):
   ```bash
   uvicorn main:app --host 127.0.0.1 --port 49152
   ```

4. Load the Chrome extension:
   - Open `chrome://extensions`
   - Enable **Developer mode**
   - Click **Load unpacked** and select the `extension/` directory

5. Usage:
   ```bash
   python cli.py list
   python cli.py run stripe -- env | grep STRIPE
   python cli.py backup
   python cli.py restore ~/keychain-vault-YYYYMMDD-HHMMSS.kvbackup
   ```
