# Term Vault (`termv`)

<div align="center">

**A beautiful, secure, and minimalist terminal vault for managing secrets, passwords, and tokens**

![Python](https://img.shields.io/badge/python-3.12+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

</div>

---

## Features

- 🔐 **Military-grade encryption** — AES-128 + HMAC with Argon2id key derivation
- 🎨 **Beautiful TUI** — Built with Textual, inspired by modern terminal apps
- 🔒 **Security-first** — Double encryption, auto-clear clipboard, no shell history leaks
- ⚡ **Fast & lightweight** — Instant unlock, minimal dependencies
- 📦 **Self-contained** — Single encrypted file, no cloud, no network calls

---

## Installation

### Using uv (recommended)

```bash
uv tool install termvault
```

### From source

```bash
git clone https://github.com/yourusername/termvault.git
cd termvault
uv sync
uv tool install .
```

---

## Quick Start

### Launch the TUI

```bash
termv
```

On first run, you'll set a master password. This password is **never stored** — it's used to derive an encryption key in memory.

### Common Commands

```bash
termv                          # Launch full TUI
termv open personal            # Open specific vault
termv copy work github-token   # Headless copy to clipboard
termv list-vaults              # List all vaults
termv list-registers work      # List registers in a vault
```

---

## Usage

### Creating Vaults

Vaults are containers for organizing your secrets:

- **Personal** — Passwords, API keys, wifi credentials
- **Work** — Work-related tokens, SSH keys
- **Infra** — Database passwords, server credentials

Press `n` or `+` to create a new vault.

### Adding Secrets (Registers)

Each vault contains **registers** — individual secret entries:

- **Name** — Unique identifier (e.g., `github-token`)
- **Value** — The secret itself (always encrypted)
- **Description** — Human-readable context
- **Tags** — Organize with `#api`, `#db`, `#ssh`, etc.

Press `n` in the register panel to add a new secret.

### Copying Secrets

Select a register and press **Enter** to copy its value to your clipboard. The value **never appears on screen** during this operation. The clipboard auto-clears after 30 seconds.

---

### 🎯 Core Capabilities
- **Multiple Vaults**: Organize secrets into logical groups (Personal, Work, Infrastructure)
- **Tagging System**: Tag and categorize password entries for easy filtering
- **Keyboard-Driven**: Navigate and manage secrets entirely with keyboard shortcuts
- **Portable Storage**: Single encrypted file at `~/.config/termvault/data.vault`

### 🛡️ Enterprise-Grade Cryptography
- **Encryption**: AES-128-CBC + HMAC-SHA256 (Fernet)
- **Key Derivation**: Argon2id (memory=65536KB, iterations=3, parallelism=4)
- **Atomic Writes**: File operations use atomic writes to prevent corruption
- **Secure Permissions**: Vault file stored with 0o600 permissions (owner read/write only)

## Keybindings

- `n` - Create new vault (when vault panel focused) or register (when register panel focused)
- `Shift+N` - Create new register in current vault
- `e` - Edit selected vault or register
- `d` - Delete selected item (with confirmation)
- `Enter` - Copy register value to clipboard (from detail panel)
- `v` - Toggle value visibility (reveal/hide secret)
- `Tab` / `←→` - Navigate between panels
- `↑↓` - Navigate list items
- `Ctrl+L` - Lock vault and return to unlock screen
- `Ctrl+Q` - Quit application
- `Escape` - Cancel dialogs Model

### Encryption

- **Master password** → Argon2id (65536 KB memory, 3 iterations, 4 parallelism) → 256-bit key
- **Vault file** → Fernet encrypted (AES-128-CBC + HMAC-SHA256)
- **Individual values** → Additionally Fernet encrypted within the vault

### What's Never Stored

- Master password (only used to derive key)
- Derived encryption key (cleared on lock/quit)
- Plaintext secrets (always encrypted at rest)

### What's Protected

- Terminal scrollback (values never printed)
- Process arguments (no secrets in `ps aux`)
- Shell history (no CLI password flags)
- Clipboard (auto-cleared after 30 seconds)

---

## Keybinds

| Key           | Action                          |
|---------------|---------------------------------|
| `Tab` / `←→`  | Navigate panels                 |
| `↑↓`          | Navigate lists                  |
| `Enter`       | Copy selected value             |
| `n` / `+`     | New vault/register              |
| `e`           | Edit selected item              |
| `d`           | Delete (with confirmation)      |
| `/`           | Search/filter                   |
| `v`           | Toggle value visibility         |
| `Ctrl+L`      | Lock session                    |
| `Ctrl+P`      | Command palette                 |
| `Ctrl+Q`      | Quit                            |
| `?`           | Help                            |

---

## Development

### Setup

```bash
# Clone and install dependencies
git clone https://github.com/yourusername/termvault.git
cd termvault
uv sync

# Run in development mode with Textual console
uv run textual run --dev src/termvault/app.py

# In another terminal, open the dev console
uv run textual console
```

### Testing

```bash
# Run all tests with coverage
uv run pytest --cov=src/termvault --cov-report=term-missing

# Run security-critical tests only
uv run pytest tests/test_crypto.py tests/test_store.py -v

# Type check
uv run mypy src/

# Lint and format
uv run ruff check src/ tests/
uv run ruff format src/ tests/
```

### Project Structure

```
termvault/
├── src/termvault/
│   ├── cli.py           # Typer CLI entry point
│   ├── app.py           # Main Textual app
│   ├── crypto.py        # Encryption & key derivation
│   ├── store.py         # Vault persistence
│   ├── models.py        # Data models
│   ├── screens/         # Textual screens
│   ├── widgets/         # Custom widgets
│   └── styles/app.tcss  # Stylesheet
└── tests/               # Test suite
```

---

## Roadmap

Intentionally **out of scope** for v1.0:

- [ ] Cloud sync or remote backends
- [ ] Team sharing / multi-user
- [ ] Browser extension / autofill
- [ ] Import from 1Password/Bitwarden/LastPass
- [ ] Password generation or strength scoring
- [ ] Two-factor authentication for unlock
- [ ] SSH key or certificate storage
- [ ] Expiry reminders or rotation policies

These may be considered for future releases based on user feedback.

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

## Contributing

Contributions welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

For security vulnerabilities, please email security@termvault.dev instead of opening a public issue.

---

<div align="center">

**Built with ❤️ using [Textual](https://textual.textualize.io/)**

</div>
