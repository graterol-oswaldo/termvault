# Term Vault — Agent Instructions

This workspace contains **Term Vault** (`termv`), a beautiful, secure terminal-based vault application for managing secrets, passwords, and tokens. Built with Python + Textualize (Textual TUI framework).

📖 **Full project specification**: [termvault-prompt.md](termvault-prompt.md)

---

## Quick Start Commands

```bash
# Bootstrap project
uv sync

# Run in dev mode with Textual dev console
uv run textual run --dev src/termvault/app.py

# Run via CLI entry point
uv run termv

# Lint, format, type check
uv run ruff check src/ tests/
uv run ruff format src/ tests/
uv run mypy src/

# Run tests
uv run pytest

# Install as global tool
uv tool install .
```

---

## Tech Stack (Non-Negotiable)

| Component         | Choice                          | Notes                                    |
|-------------------|---------------------------------|------------------------------------------|
| Language          | Python ≥ 3.12                   | Use modern Python features               |
| Package manager   | `uv`                            | Treat as proper installable package      |
| TUI framework     | `textual` (Textualize)          | All UI must use Textual, not curses/rich |
| CLI entry point   | `typer`                         | For subcommand dispatch                  |
| Encryption        | `cryptography` (Fernet)         | AES-128-CBC + HMAC-SHA256                |
| Key derivation    | `argon2-cffi` (Argon2id)        | memory=65536, iter=3, parallelism=4      |
| Clipboard         | `pyperclip`                     | Handle exceptions gracefully             |
| Storage           | Encrypted JSON (single `.vault` file) | `$XDG_CONFIG_HOME/termvault/data.vault` |
| Build backend     | `hatchling`                     | Build system for uv                      |
| Linting/Format    | `ruff`                          | Line length: 100                         |
| Type checking     | `mypy`                          | Strict mode enabled                      |
| Testing           | `pytest` + `pytest-asyncio`     | Target ≥80% coverage for crypto/store    |

---

## Project Structure

```
termvault/
├── pyproject.toml
├── src/
│   └── termvault/
│       ├── __init__.py          # package version
│       ├── __main__.py          # python -m termvault entry
│       ├── cli.py               # Typer CLI (termv command)
│       ├── app.py               # Main Textual App class
│       ├── crypto.py            # Encryption/decryption, key derivation
│       ├── store.py             # Vault persistence layer
│       ├── models.py            # Data models (Vault, Register)
│       ├── screens/             # Textual screens (unlock, dashboard, forms)
│       ├── widgets/             # Custom widgets (lists, detail panel)
│       └── styles/
│           └── app.tcss         # Textual CSS stylesheet
└── tests/
    ├── test_crypto.py
    ├── test_store.py
    └── test_models.py
```

**Critical**: Use `src/` layout. Entry point: `termv` command → `termvault.cli:app`.

---

## Security Requirements (Non-Negotiable)

1. **Master password never stored** — only used to derive encryption key in memory
2. **Values hidden by default** — render as `••••••••`, never in plaintext unless explicitly revealed
3. **Clipboard copy without display** — copying a value to clipboard must NEVER show it on screen
4. **Auto-clear clipboard** — after 30 seconds (if app still running)
5. **Session lock** — clear derived key from memory, return to unlock screen
6. **No shell history leakage** — sensitive values NEVER passed as CLI arguments (use Textual's `Input(password=True)`)
7. **Double encryption** — entire vault file encrypted + each register's `value` field additionally encrypted within the JSON

### Common Security Pitfalls to Avoid
- ❌ Never log, print, or write secret values to terminal scrollback
- ❌ Never store master password (even hashed)
- ❌ Never use `input()` for secrets (use Textual's `Input(password=True)`)
- ❌ Don't show decrypted values in list views, only in detail panel with explicit reveal
- ❌ Don't pass secrets as CLI args (`termv copy` must prompt interactively)

---

## Data Model

### Vault
- `id` (UUID4), `name` (unique, required), `description` (optional), `created_at`, `updated_at`

### Register (entry in a vault)
- `id` (UUID4), `vault_id` (FK), `name` (unique within vault), `description` (optional), `value` (required, encrypted), `tags` (list[str]), `created_at`, `updated_at`

### Storage Format
- Single file: `$XDG_CONFIG_HOME/termvault/data.vault`
- Entire JSON encrypted with Fernet (key derived from master password + salt via Argon2id)
- Each register's `value` field is additionally encrypted within the JSON
- Salt stored in cleartext header (not secret)

---

## UI/UX Conventions

### Layout
Three-panel dashboard: **Vaults** (left) | **Registers** (center) | **Detail** (right)

### Colour Palette (in `app.tcss`)
```tcss
--primary:      #7C3AED   /* violet — brand accent */
--secondary:    #06B6D4   /* cyan */
--success:      #22C55E   /* green */
--warning:      #F59E0B   /* amber */
--danger:       #EF4444   /* red */
--surface:      #1E1E2E   /* panel background */
--surface-alt:  #2A2A3E   /* alternate rows */
--border:       #3B3B52
--text:         #CDD6F4
--text-muted:   #6C7086
--secret-mask:  #F59E0B   /* for •••• rendering */
```

### Value Display Rules
- **Hidden**: `🔒 ••••••••` in `--secret-mask` colour
- **Revealed**: Show in `--danger` colour with `⚠ ` prefix (signals sensitivity)
- **Never show in list views** — only in detail panel with explicit toggle

### Keybinds (Standard)
- `Tab`/`←→`: Panel navigation | `↑↓`: List navigation
- `Enter`: Copy value to clipboard | `n`/`+`: New item
- `e`: Edit | `d`: Delete | `v`: Toggle value visibility
- `Ctrl+L`: Lock session | `Ctrl+P`: Command palette | `Ctrl+Q`: Quit

---

## Development Workflow

### File Creation Order (Recommended)
1. `pyproject.toml` — define dependencies and project metadata
2. `src/termvault/__init__.py` — package version
3. `src/termvault/models.py` — data classes (Vault, Register)
4. `src/termvault/crypto.py` — encryption/decryption, key derivation
5. `tests/test_crypto.py` — test crypto module first (critical security component)
6. `src/termvault/store.py` — persistence layer using crypto module
7. `tests/test_store.py` — test persistence
8. `src/termvault/screens/unlock.py` — unlock screen
9. `src/termvault/widgets/` — custom widgets
10. `src/termvault/screens/dashboard.py` — main screen with panels
11. `src/termvault/app.py` — compose screens into Textual app
12. `src/termvault/cli.py` — Typer CLI entry point
13. `src/termvault/styles/app.tcss` — stylesheet

### Testing Strategy
- **Priority**: `crypto.py` and `store.py` must have ≥80% coverage
- Use `pytest-asyncio` for async Textual tests
- Test crypto with known test vectors (if available)
- Mock file I/O in store tests

### Common Development Issues
- **Textual dev mode**: Always use `textual run --dev` during development to enable the dev console
- **Async issues**: Textual is async; use `async def` for widget methods that do I/O
- **Clipboard errors**: `pyperclip` fails on headless servers — catch `PyperclipException` and show value in tooltip instead
- **XDG paths**: Use `os.environ.get('XDG_CONFIG_HOME', os.path.expanduser('~/.config'))`

---

## Out of Scope (v1)
- Cloud sync, multi-user, browser extension, autofill
- Import from other password managers (1Password, Bitwarden, etc.)
- Password generation or strength scoring
- 2FA for vault unlock
- SSH key storage
- Expiry/rotation policies

Document these in README.md under **Roadmap** to show intentional scope limitation.

---

## When Implementing Features

1. **Always prioritize security** — if uncertain about crypto implementation, ask before proceeding
2. **Follow the spec** — [termvault-prompt.md](termvault-prompt.md) is authoritative
3. **Textual patterns** — use Textual's reactive attributes, compose-based widgets, and TCSS for styling (not inline styles)
4. **Type everything** — mypy strict mode is enabled; all functions must have type annotations
5. **Test security-critical code first** — crypto and storage modules are highest priority

---

## Questions to Ask Before Starting

- [ ] Are all dependencies available in `pyproject.toml`?
- [ ] Is the encryption implementation using Fernet + Argon2id correctly?
- [ ] Are secret values protected from terminal scrollback in all code paths?
- [ ] Is the UI following the three-panel layout and colour palette?
- [ ] Are tests written for crypto and storage modules?

---

## Agent Customizations

This workspace includes specialized skills and hooks to maintain security and code quality:

- **`/security-review`** — Comprehensive security audit checklist for crypto, storage, UI, and clipboard code
- **`/dev`** — Development workflow automation (test, lint, format, type check, boilerplate generation)
- **Pre-commit hook** — Automated security validation before git commits (scans for secrets, validates crypto tests)

Use these frequently during development to catch security issues early.

---

*This file helps AI agents understand Term Vault's architecture and conventions. For complete requirements, see [termvault-prompt.md](termvault-prompt.md).*
