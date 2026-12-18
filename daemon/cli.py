from datetime import datetime
import os
from pathlib import Path
import subprocess
from cryptography.fernet import InvalidToken
import typer
from vault import (
    get_connection,
    fetch_project_secrets,
    create_encrypted_backup,
    restore_encrypted_backup,
)

app = typer.Typer(help="Keychain Vault CLI")


@app.command("list")
def list_secrets(project: str = typer.Option(None, help="Filter by project group")):
    conn = get_connection()
    if project:
        rows = conn.execute(
            "SELECT id, project_group, provider, env_var, environment FROM secrets WHERE project_group = ?",
            (project,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, project_group, provider, env_var, environment FROM secrets"
        ).fetchall()
    conn.close()

    for row in rows:
        typer.echo(f"[{row[0]}] {row[1]} | {row[2]} | {row[3]} ({row[4]})")


@app.command("run")
def run_with_secrets(
    project: str = typer.Argument(..., help="Project group to inject"),
    command: list[str] = typer.Argument(..., help="Command to execute (after --)"),
):
    secrets = fetch_project_secrets(project)
    if not secrets:
        typer.echo(f"No secrets found for project '{project}'", err=True)
        raise typer.Exit(1)

    env = os.environ.copy()
    env.update(secrets)
    typer.echo(f"Injecting {len(secrets)} encrypted secrets for '{project}' into memory...")
    result = subprocess.run(command, env=env)
    raise typer.Exit(result.returncode)


@app.command("backup")
def backup_vault(
    output: Path = typer.Option(
        None,
        "--output",
        "-o",
        help="Destination path for the encrypted backup file",
    )
):
    """Export an encrypted, password-protected snapshot of the vault."""
    if output is None:
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        output = Path.home() / f"keychain-vault-{timestamp}.kvbackup"

    passphrase = typer.prompt("Enter backup encryption passphrase", hide_input=True)
    confirm = typer.prompt("Confirm passphrase", hide_input=True)
    if passphrase != confirm:
        typer.echo("Passphrases do not match.", err=True)
        raise typer.Exit(1)

    saved_path = create_encrypted_backup(output, passphrase)
    typer.echo(f"Encrypted backup saved to {saved_path} (permissions: 0600)")


@app.command("restore")
def restore_vault(
    backup_file: Path = typer.Argument(..., help="Path to the .kvbackup file"),
    overwrite: bool = typer.Option(
        False,
        "--overwrite",
        help="Replace existing vault instead of merging missing secrets",
    ),
):
    """Restore secrets from an encrypted .kvbackup snapshot."""
    passphrase = typer.prompt("Enter backup decryption passphrase", hide_input=True)
    try:
        count = restore_encrypted_backup(backup_file, passphrase, overwrite=overwrite)
        typer.echo(f"Restore complete: {count} secret(s) imported into local vault.")
    except InvalidToken:
        typer.echo("Decryption failed: incorrect passphrase or corrupted file.", err=True)
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
