# Changelog

All notable changes to Term Vault will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- **Interactive Three-Panel Dashboard**: Complete UI with vaults | registers | detail panels
- **VaultList Widget**: Interactive vault list with selection and navigation
- **RegisterList Widget**: Register list displaying tags and descriptions
- **RegisterDetail Panel**: Secure value display with masked/revealed states
- **VaultFormScreen**: Modal for creating and editing vaults with real-time validation
- **RegisterFormScreen**: Modal for creating/editing registers with password input and visibility toggle
- **Clipboard Integration**: Copy values to clipboard with auto-clear after 30 seconds
- **Comprehensive Keybindings**:
  - `n` - New vault (context-aware)
  - `Shift+N` - New register in current vault
  - `e` - Edit selected vault or register
  - `Enter` - Copy register value to clipboard
  - `v` - Toggle value visibility (reveal/hide)
  - `Ctrl+L` - Lock vault session
  - `Ctrl+Q` - Quit application
- **Full CRUD Operations**: Create, read, update, delete for vaults and registers
- **Security-First Value Display**: All secrets masked by default (`🔒 ••••••••`), revealed with warning prefix (`⚠ `), never logged

### Changed
- Dashboard fully wired with all widgets and event handlers
- Updated to include `types-pyperclip` for complete type checking

### Technical
- All code passes mypy strict type checking
- All code passes ruff linting
- 44 tests passing with ≥85% coverage on security-critical code

## [0.1.0] - 2026-06-24

### Added

#### Security & Cryptography
- Argon2id key derivation from master password (65536 KB memory, 3 iterations, 4 parallelism)
- Fernet encryption (AES-128-CBC + HMAC-SHA256) for all data
- Double encryption: file-level + value-level for register secrets
- Atomic file writes with proper permissions (0o600 for vault file, 0o700 for directory)
- Master password never stored, only used to derive encryption key in memory
- Timing-safe password verification
- Comprehensive security test suite (95% coverage for crypto module, 86% for store module)

#### Data Models
- `Vault` model for organizing secrets into containers
- `Register` model for individual secret entries (with encrypted values)
- UUID-based identifiers for all entities
- ISO 8601 timestamps for created_at/updated_at fields
- Tag support for register categorization

#### Storage & Persistence
- Single encrypted vault file at `$XDG_CONFIG_HOME/termvault/data.vault`
- JSON serialization with double encryption
- CRUD operations for vaults and registers
- Automatic save on all mutations
- Lock/unlock functionality to clear sensitive data from memory
- Duplicate name detection (vault names globally unique, register names unique per vault)

#### User Interface (Basic)
- Unlock screen for master password entry
- Basic dashboard layout (three-panel design placeholder)
- Textual CSS stylesheet with Term Vault color palette
  - Primary: #7C3AED (violet)
  - Danger: #EF4444 (red)
  - Surface: #1E1E2E (dark background)
  - Secret mask: #F59E0B (amber for ••••)

#### CLI Commands
- `termv` - Launch the TUI (default command)
- `termv version` - Print version information
- `termv open <vault>` - Launch with specific vault (stub)
- `termv copy <vault> <register>` - Headless clipboard copy (stub)
- `termv list-vaults` - List all vaults (stub)
- `termv list-registers <vault>` - List registers in vault (stub)

#### Developer Tools & Infrastructure
- `uv` package manager integration
- `pyproject.toml` with all dependencies configured
- Comprehensive test suite (44 tests, all passing)
  - 18 crypto tests
  - 26 store tests
- Development workflows via `/dev` skill
- Security review checklist via `/security-review` skill
- Pre-commit hook for security validation
- Type checking with mypy (strict mode)
- Linting and formatting with ruff
- Code coverage reporting with pytest-cov

#### Documentation
- Comprehensive README with features, installation, usage, and security model
- Agent instructions (AGENTS.md) for AI coding assistants
- Security review skill for code auditing
- Development workflow skill for common tasks

### Security Notes

This release implements the core security architecture:
- ✅ Master password never stored (only used for key derivation)
- ✅ Secrets never logged or printed
- ✅ Double encryption (file + value level)
- ✅ Atomic writes with restrictive permissions
- ✅ HMAC validation prevents tampering
- ✅ No shell history leakage (no password CLI flags)

**Important**: While the crypto and storage layers are production-ready and thoroughly tested, the UI is currently a basic placeholder. Full TUI functionality (vault management, register CRUD, clipboard operations) will be implemented in future releases.

### Known Limitations

- UI is minimal (unlock screen + basic dashboard layout only)
- No interactive vault/register management yet
- Headless CLI commands (copy, list-*) are stubs
- No clipboard integration yet
- No command palette
- No search/filter functionality

### Testing

- 44 tests passing
- 95.45% coverage on crypto module
- 86.33% coverage on store module
- All security-critical paths tested
- Type checking passes (mypy strict mode)
- Linting passes (ruff)

[0.1.0]: https://github.com/yourusername/termvault/releases/tag/v0.1.0
