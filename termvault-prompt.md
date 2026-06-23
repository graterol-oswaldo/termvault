# Term Vault — Engineering Prompt

## Project Overview

Build **Term Vault** (`termv`), a beautiful, secure, and minimalist terminal vault application for storing and managing secrets, passwords, API tokens, hashes, and other sensitive credentials. The app is a fully interactive TUI (Text User Interface) built with the **Python + Textualize stack** and managed with **uv**.

---

## Tech Stack & Tooling

| Concern           | Choice                                      |
|-------------------|---------------------------------------------|
| Language          | Python ≥ 3.12                               |
| Package manager   | `uv` (treat as a proper installable package)|
| TUI framework     | `textual` (Textualize)                      |
| Terminal output   | `rich` (bundled with Textual)               |
| CLI entry point   | `typer` (for subcommand dispatch into TUI)  |
| Encryption        | `cryptography` (Fernet / AES-128 + HMAC)    |
| Key derivation    | `argon2-cffi` (Argon2id for master password)|
| Clipboard         | `pyperclip`                                 |
| Data storage      | Encrypted JSON — single `.vault` file       |
| Config location   | `$XDG_CONFIG_HOME/termvault/` (fallback: `~/.config/termvault/`) |
| Build backend     | `hatchling`                                 |
| Linting/Formatting| `ruff`                                      |
| Type checking     | `mypy`                                      |
| Testing           | `pytest` + `pytest-asyncio`                 |

---

## Project Structure

Initialize as a proper uv package (`uv init --package termvault`) with `src/` layout:

```
termvault/
├── pyproject.toml
├── uv.lock
├── README.md
├── .python-version
├── .gitignore
├── src/
│   └── termvault/
│       ├── __init__.py          # package version
│       ├── __main__.py          # python -m termvault entry
│       ├── cli.py               # Typer CLI entry point (termv command)
│       ├── app.py               # Main Textual App class
│       ├── crypto.py            # Encryption/decryption, key derivation
│       ├── store.py             # Vault data model, persistence layer
│       ├── models.py            # Pydantic-style dataclasses (Vault, Register)
│       ├── screens/
│       │   ├── __init__.py
│       │   ├── unlock.py        # Master password unlock screen
│       │   ├── dashboard.py     # Main dashboard (vault list + register list)
│       │   ├── vault_form.py    # Create / rename vault modal
│       │   └── register_form.py # Create / edit register modal
│       ├── widgets/
│       │   ├── __init__.py
│       │   ├── vault_list.py    # Sidebar widget: list of vaults
│       │   ├── register_list.py # Main panel: list of registers for selected vault
│       │   └── register_detail.py # Detail/preview panel for a selected register
│       └── styles/
│           └── app.tcss         # Textual CSS stylesheet
└── tests/
    ├── __init__.py
    ├── test_crypto.py
    ├── test_store.py
    └── test_models.py
```

### `pyproject.toml` skeleton

```toml
[project]
name = "termvault"
version = "0.1.0"
description = "A beautiful terminal vault for secrets, passwords, and tokens"
readme = "README.md"
requires-python = ">=3.12"
license = { text = "MIT" }
keywords = ["vault", "password-manager", "secrets", "tui", "terminal"]
dependencies = [
    "textual>=0.80.0",
    "typer>=0.12.0",
    "cryptography>=42.0.0",
    "argon2-cffi>=23.1.0",
    "pyperclip>=1.9.0",
]

[project.scripts]
termv = "termvault.cli:app"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[dependency-groups]
dev = [
    "ruff>=0.4.0",
    "mypy>=1.10.0",
    "pytest>=8.2.0",
    "pytest-asyncio>=0.23.0",
    "textual-dev>=1.5.0",
]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.mypy]
python_version = "3.12"
strict = true

[tool.hatch.build.targets.wheel]
packages = ["src/termvault"]
```

---

## Data Model

### Vault
```
Vault:
  id:          str  (UUID4, internal)
  name:        str  (unique, user-visible, required)
  description: str  (optional)
  created_at:  datetime
  updated_at:  datetime
```

### Register (entry inside a vault)
```
Register:
  id:          str       (UUID4, internal)
  vault_id:    str       (FK to Vault.id)
  name:        str       (unique within vault, required — used to select the entry)
  description: str       (optional, human-readable context)
  value:       str       (required — the secret/password/token/hash; always stored encrypted)
  tags:        list[str] (zero or more free-form tags)
  created_at:  datetime
  updated_at:  datetime
```

### On-disk format
A single file `$XDG_CONFIG_HOME/termvault/data.vault`:
- A JSON blob encrypted with **Fernet** (AES-128-CBC + HMAC-SHA256).
- Key derived from **master password + random salt** using **Argon2id** (memory=65536, iterations=3, parallelism=4).
- Salt stored alongside the encrypted blob in a cleartext header block (salt is not secret).
- The file is only decrypted in memory for the duration of the session; it is re-encrypted and written on every mutation.
- The `value` field of every register is **additionally** stored as a separate Fernet-encrypted string within the JSON so even a partial decryption bug cannot expose secrets in plaintext.

---

## Security Requirements

1. **Master password**: Required on app launch. Never stored — only used to derive the encryption key in memory.
2. **Secret values hidden by default**: In every list or detail view, the `value` field must render as `••••••••` until the user explicitly reveals it (toggle with a keybind or a show/hide button). The value is never written to terminal scrollback when hidden.
3. **Clipboard copy without display**: Selecting a register by name copies its `value` to the system clipboard silently. The value never appears on screen during this operation. A brief, non-revealing confirmation toast is shown: `"[register name] copied to clipboard"`.
4. **Auto-clear clipboard**: After 30 seconds, the clipboard is cleared automatically (if the app is still running).
5. **Session lock**: Provide a lock action (keybind) that clears the derived key from memory and returns to the unlock screen without exiting the app.
6. **No shell history leakage**: Sensitive values must never be passed as CLI arguments — all secret input goes through Textual's `Input` widget in password mode (`password=True`).

---

## CLI Interface (`termv`)

The `termv` command is the single entry point. Subcommands:

```
termv                          # Launch the full TUI (default, no subcommand)
termv open [VAULT_NAME]        # Launch TUI and pre-select the given vault
termv copy <VAULT> <REGISTER>  # Headless: unlock, copy value to clipboard, exit
termv list-vaults              # Headless: print vault names (no secrets shown)
termv list-registers <VAULT>   # Headless: print register names in a vault (no secrets)
termv version                  # Print version and exit
termv --help                   # Standard help
```

Headless commands that touch secrets (e.g. `copy`) must prompt for the master password interactively (no `--password` flag).

---

## TUI Screens & UX

### 1. Unlock Screen
- Shown on startup and after a session lock.
- Displays the app logo/wordmark in ASCII art (`Term Vault`).
- Single `Input(password=True)` for master password.
- On first run (no vault file), prompt to set and confirm a master password.
- Smooth transition animation to the Dashboard on success.

### 2. Dashboard (main screen)
Three-panel layout (responsive, adapts to terminal width):

```
┌─────────────────────────────────────────────────────────────────────┐
│  Term Vault                                          [?] [lock] [q] │
├───────────────┬──────────────────────────┬──────────────────────────┤
│  VAULTS       │  REGISTERS               │  DETAIL                  │
│               │                          │                          │
│  > personal   │  > github-token    #api  │  Name:  github-token     │
│    work       │    stripe-key      #api  │  Vault: personal         │
│    infra      │    db-prod-pass    #db   │  Tags:  #api             │
│               │    wifi-home             │  Desc:  GitHub PAT       │
│               │                          │  Value: ••••••••    [👁] │
│               │                          │                          │
│  [+] New vault│  [+] New  [e] Edit       │  [↵] Copy  [e] Edit      │
│               │  [d] Del  [/] Search     │  [d] Delete              │
├───────────────┴──────────────────────────┴──────────────────────────┤
│  ^P Command Palette  ^L Lock  ^Q Quit  Tab Navigate  / Search       │
└─────────────────────────────────────────────────────────────────────┘
```

**Left panel — Vault List**
- Scrollable list of vault names.
- Arrow keys or mouse to select. Selected vault filters the centre panel.
- Keybinds: `n` / `+` → create vault, `r` → rename vault, `d` → delete vault (confirm dialog).

**Centre panel — Register List**
- Shows all registers for the selected vault.
- Each row: `[name]  [description excerpt]  [tag pills]`.
- Value column is NOT shown in the list — only in the detail panel.
- Keybinds: `n` / `+` → create register, `e` → edit register, `d` → delete (confirm), `Enter` → copy value to clipboard + show detail, `/` → fuzzy filter.

**Right panel — Register Detail**
- Shows full metadata of selected register.
- Value rendered as `••••••••` with a toggle button `[👁 Show]` / `[🙈 Hide]`.
- When revealed, value is shown only in this panel, never in the list.
- `Enter` or `c` → copy value, `e` → edit.

### 3. Vault Form Modal
- Fields: Name (required), Description (optional).
- Used for both create and rename.
- Validates uniqueness of name in real time.

### 4. Register Form Modal
- Fields: Name (required, unique within vault), Description (optional), Value (required, `password=True` input by default with reveal toggle), Tags (comma-separated or tag pills with `+` button), Vault (dropdown to move between vaults).
- Inline validation: Name must be unique within the vault. Value must not be empty.

### 5. Command Palette (Ctrl+P)
- Textual's built-in command palette, extended with app-specific commands:
  - `New vault`, `New register`, `Lock session`, `Copy <register name>`, `Search registers`.

### 6. Confirm Dialog
- Reusable modal for destructive actions (delete vault, delete register).
- `[Delete]` (red) / `[Cancel]` (neutral).

---

## Keybinds Reference

| Key           | Action                                |
|---------------|---------------------------------------|
| `Tab` / `←→`  | Move focus between panels             |
| `↑↓`          | Navigate list items                   |
| `Enter`       | Copy selected register value          |
| `n` or `+`    | New vault / register (context-aware)  |
| `e`           | Edit selected item                    |
| `d`           | Delete selected item (with confirm)   |
| `r`           | Rename selected vault                 |
| `/`           | Fuzzy search / filter registers       |
| `v`           | Toggle value visibility in detail     |
| `Ctrl+L`      | Lock session                          |
| `Ctrl+P`      | Open command palette                  |
| `Ctrl+Q`      | Quit                                  |
| `?`           | Show help overlay                     |
| `Esc`         | Close modal / cancel                  |

---

## Visual Design

### Aesthetic
- **Minimalist, modern, colourful.** Dark terminal background.
- Inspired by tools like `lazygit`, `btop`, and `k9s` — clean lines, purposeful colour.
- No visual clutter. Every element has a purpose.

### Colour Palette (define in `app.tcss`)
```
--primary:      #7C3AED   /* violet — brand accent */
--secondary:    #06B6D4   /* cyan — secondary highlights */
--success:      #22C55E   /* green — confirmations */
--warning:      #F59E0B   /* amber — caution */
--danger:       #EF4444   /* red — destructive actions */
--surface:      #1E1E2E   /* dark blue-grey — panel background */
--surface-alt:  #2A2A3E   /* slightly lighter — alternate rows */
--border:       #3B3B52   /* subtle borders */
--text:         #CDD6F4   /* off-white — primary text */
--text-muted:   #6C7086   /* muted — secondary info */
--secret-mask:  #F59E0B   /* amber — the •••• mask colour */
```

### Typography & Components
- Use `Rich` markup for coloured tag pills: `[bold cyan]#api[/]`.
- Vault list selected item: highlighted with `--primary` background.
- Register list: alternating row background (`--surface` / `--surface-alt`).
- Value field when hidden: render in `--secret-mask` colour with a lock icon prefix `🔒 ••••••••`.
- Value field when revealed: render in `--danger` colour with a warning prefix `⚠  ` to signal sensitivity.
- Toasts: use `app.notify()` for non-blocking confirmations (e.g. "Copied!", "Vault deleted").
- Header: show app name + current vault name. Footer: live keybind hints that update with focus context.

---

## Error Handling & Edge Cases

- **Wrong master password**: Show an inline error on the unlock screen. Do not reveal whether a vault file exists (timing-safe comparison).
- **Corrupt vault file**: Show a recovery screen explaining the file is unreadable and offer to reset (with a double-confirm).
- **Empty vault**: Show a friendly empty state with a prompt to create the first register.
- **Clipboard unavailable** (headless servers): Catch `pyperclip.PyperclipException` and show a fallback reveal-and-copy tooltip instead.
- **Duplicate name**: Validate in real time in forms with inline error text. Prevent submission.
- **Value too long**: Warn if value exceeds 10 KB (unusual for a secret, may indicate wrong paste).

---

## Development Commands

```bash
# Bootstrap
uv sync

# Run the TUI in dev mode (with Textual dev console)
uv run textual run --dev src/termvault/app.py

# Run via the CLI entry point
uv run termv

# Open the Textual dev console (in a separate terminal)
uv run textual console

# Lint & format
uv run ruff check src/ tests/
uv run ruff format src/ tests/

# Type check
uv run mypy src/

# Tests
uv run pytest

# Install as a tool (globally accessible as `termv`)
uv tool install .
```

---

## Out of Scope (v1)

- Cloud sync or remote backends.
- Multi-user / team sharing.
- Browser extension or autofill.
- Import from 1Password / Bitwarden / LastPass.
- Password strength scoring or generation (nice-to-have in v2).
- Two-factor authentication for vault unlock.
- SSH key or certificate storage.
- Expiry reminders or rotation policies.

These should be noted in `README.md` under a **Roadmap** section to show intentional scope.

---

## Deliverables

1. Fully working `termv` TUI application satisfying all features above.
2. `pyproject.toml` configured so `uv tool install .` makes `termv` globally available.
3. `README.md` with install instructions, usage examples, screenshot (use `textual screenshot`), and roadmap.
4. `CHANGELOG.md` starting at `v0.1.0`.
5. Unit tests for `crypto.py` and `store.py` with ≥ 80 % line coverage.
6. `app.tcss` stylesheet implementing the colour palette above.
