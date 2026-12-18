# Keyclip — Open-Core Roadmap

## Phase 1: Core Reliability & Portability

Goal: Make the local daemon, encrypted vault, and CLI rock-solid, self-contained, and safe across machine migrations.

- [x] **Cross-Machine Portable Backups (`keyclip backup` / `keyclip restore`)**
  - Re-key temporary snapshots via `sqlcipher_export` using the user-supplied backup passphrase so `.kcbackup` files restore on a brand-new machine without needing the old keyring.
- [ ] **Auto-Provisioned `BRIDGE_TOKEN`**
  - Generate a cryptographically random `BRIDGE_TOKEN` on first daemon boot (`~/.local/share/keyclip/bridge.token`, mode `0600`) and display/copy it during setup so users never run with the default placeholder token.
- [ ] **Expanded Regex Fast-Path Rules**
  - Add zero-latency detection rules for Supabase (`sbp_`), Twilio (`SK...` / `AC...`), Cloudflare, Vercel, Resend (`re_`), SendGrid (`SG.`), Hugging Face (`hf_`), and PEM/SSH private key headers.
- [ ] **Smart Pairing & Collision Handling**
  - Namespace duplicate `env_var` names within the same `project_group` (e.g., `STRIPE_SECRET_KEY` vs. `STRIPE_SECRET_KEY_2`) and auto-pair `CLIENT_ID` + `CLIENT_SECRET` credentials copied from the same domain.

## Phase 2: CLI Ergonomics

Goal: Eliminate every reason to open a plaintext `.env` file or browser dashboard during daily development.

- [ ] **Interactive Search & Auto-Wiping Clipboard (`keyclip copy`)**
  - Fuzzy-search secrets via built-in prompt or optional `fzf` picker, copy the selected value to Wayland (`wl-copy`) or X11 (`xclip`), and automatically wipe the clipboard after 15 seconds.
- [ ] **Repo Auto-Injection (`.keyclip.toml` & `keyclip run`)**
  - Support a non-sensitive `.keyclip.toml` manifest inside Git repos (mapping `project_group` and required variable names) so `keyclip run -- npm run dev` injects the right keys without passing the project name.
- [ ] **Manual Secret Management (`keyclip add` / `keyclip edit` / `keyclip rm`)**
  - Insert secrets not copied from Chrome (e.g., database URLs, SSH passphrases), rename auto-generated `env_var` labels, or delete stale keys.
- [ ] **Time-Limited `.env` Export (`keyclip export --ttl`)**
  - Escape hatch for tools/IDEs requiring a `.env` file on disk, with `--ttl` to auto-shred the file after a set duration.

## Phase 3: Local Management API & Extension Polish

Goal: Expose a complete local REST management API on `127.0.0.1:49152` for external UIs/scripts and tighten browser capture controls.

- [ ] **Local REST Management API (`127.0.0.1:49152`)**
  - Add authenticated endpoints: `GET /secrets`, `PATCH /secrets/{id}`, `DELETE /secrets/{id}`, `GET /projects`, and `GET /health`.
- [ ] **Chrome Extension Popup Controls**
  - Show daemon connection status, a "Pause Capture for 10m" toggle, and the last 3 captured variable names (masked) with an instant "Undo / Delete" action.
- [ ] **DOM & Multi-Field Form Detection**
  - Detect "Reveal / Copy" button clicks on developer portals (AWS Console, GCP, Stripe, GitHub, Cloudflare) to capture surrounding field labels even when copied via a copy icon.
