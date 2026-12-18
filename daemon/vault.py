import base64
import os
import secrets
import tempfile
import time
from pathlib import Path
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from sqlcipher3 import dbapi2 as sqlite
from config import DB_PATH, get_or_create_master_key

SALT_SIZE = 16
KDF_ITERATIONS = 600_000


def _sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def get_connection():
    is_new = not DB_PATH.exists()
    conn = sqlite.connect(str(DB_PATH))
    if is_new:
        os.chmod(DB_PATH, 0o600)

    master_key = get_or_create_master_key()
    conn.execute(f"PRAGMA key = {_sql_literal(master_key)};")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS secrets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_group TEXT NOT NULL,
            provider TEXT NOT NULL,
            env_var TEXT NOT NULL,
            secret_value TEXT NOT NULL,
            secret_type TEXT,
            environment TEXT,
            source_url TEXT,
            created_at INTEGER NOT NULL
        );
    """)
    conn.commit()
    return conn


def save_secret(project_group: str, meta: dict, secret_value: str, source_url: str) -> dict:
    conn = get_connection()
    now = int(time.time())

    existing = conn.execute(
        "SELECT id, env_var FROM secrets WHERE secret_value = ?", (secret_value,)
    ).fetchone()
    if existing:
        conn.close()
        return {"status": "duplicate", "id": existing[0], "env_var": existing[1]}

    recent = conn.execute(
        "SELECT project_group FROM secrets WHERE source_url = ? AND created_at >= ? ORDER BY id DESC LIMIT 1",
        (source_url, now - 120),
    ).fetchone()
    group = recent[0] if recent else project_group

    cur = conn.execute(
        """
        INSERT INTO secrets (project_group, provider, env_var, secret_value, secret_type, environment, source_url, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            group,
            meta.get("provider", "Unknown"),
            meta.get("suggested_env_var", "API_KEY"),
            secret_value,
            meta.get("secret_type", "token"),
            meta.get("environment", "unknown"),
            source_url,
            now,
        ),
    )
    conn.commit()
    secret_id = cur.lastrowid
    conn.close()
    return {
        "status": "saved",
        "id": secret_id,
        "project_group": group,
        "env_var": meta["suggested_env_var"],
    }


def fetch_project_secrets(project_group: str) -> dict[str, str]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT env_var, secret_value FROM secrets WHERE project_group = ? ORDER BY created_at ASC",
        (project_group,),
    ).fetchall()
    conn.close()
    return {env_var: val for env_var, val in rows}


def _derive_backup_key(passphrase: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=KDF_ITERATIONS,
    )
    return base64.urlsafe_b64encode(kdf.derive(passphrase.encode("utf-8")))


def create_encrypted_backup(output_path: Path, passphrase: str) -> Path:
    """Creates a portable SQLCipher snapshot re-keyed with the backup passphrase and wraps it in Fernet."""
    if not passphrase:
        raise ValueError("Backup passphrase must not be empty.")

    output_path = Path(output_path)
    conn = get_connection()
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_db = Path(tmpdir) / "snapshot.db"
            conn.commit()
            conn.execute("ATTACH DATABASE ? AS backup KEY ?;", (str(tmp_db), passphrase))
            try:
                conn.execute("SELECT sqlcipher_export('backup');")
            finally:
                conn.execute("DETACH DATABASE backup;")
            os.chmod(tmp_db, 0o600)
            raw_bytes = tmp_db.read_bytes()
    finally:
        conn.close()

    salt = secrets.token_bytes(SALT_SIZE)
    fernet = Fernet(_derive_backup_key(passphrase, salt))
    encrypted_blob = salt + fernet.encrypt(raw_bytes)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(encrypted_blob)
    os.chmod(output_path, 0o600)
    return output_path


def restore_encrypted_backup(backup_path: Path, passphrase: str, overwrite: bool = False) -> int:
    """Decrypts a .kvbackup file and merges or replaces the local vault."""
    if not passphrase:
        raise ValueError("Backup passphrase must not be empty.")

    backup_path = Path(backup_path)
    if not backup_path.exists():
        raise FileNotFoundError(f"Backup file not found: {backup_path}")

    blob = backup_path.read_bytes()
    if len(blob) <= SALT_SIZE:
        raise ValueError("Invalid or corrupted backup file.")

    salt, ciphertext = blob[:SALT_SIZE], blob[SALT_SIZE:]
    fernet = Fernet(_derive_backup_key(passphrase, salt))
    raw_db_bytes = fernet.decrypt(ciphertext)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_db = Path(tmpdir) / "restored.db"
        tmp_db.write_bytes(raw_db_bytes)
        os.chmod(tmp_db, 0o600)

        src_conn = sqlite.connect(str(tmp_db))
        try:
            src_conn.execute(f"PRAGMA key = {_sql_literal(passphrase)};")
            rows = src_conn.execute(
                "SELECT project_group, provider, env_var, secret_value, secret_type, environment, source_url, created_at FROM secrets"
            ).fetchall()
        finally:
            src_conn.close()

        if overwrite and DB_PATH.exists():
            DB_PATH.unlink()

        dest_conn = get_connection()
        try:
            restored_count = 0
            for row in rows:
                exists = dest_conn.execute(
                    "SELECT 1 FROM secrets WHERE secret_value = ?", (row[3],)
                ).fetchone()
                if not exists:
                    dest_conn.execute(
                        """
                        INSERT INTO secrets (project_group, provider, env_var, secret_value, secret_type, environment, source_url, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        row,
                    )
                    restored_count += 1
            dest_conn.commit()
        finally:
            dest_conn.close()
        return restored_count
