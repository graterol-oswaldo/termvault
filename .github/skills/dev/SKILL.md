---
name: dev
description: 'Development workflow automation for Term Vault. Use for running tests with coverage, linting, formatting, type checking, creating Textual boilerplate, testing crypto operations.'
argument-hint: 'test|lint|format|check|all|widget <name>|screen <name>'
---

# Term Vault Development Workflow

Automates common development tasks for Term Vault to ensure code quality, security, and consistency.

## When to Use

- Running the full test suite with coverage reports
- Linting, formatting, and type checking in one command
- Creating new Textual screens or widgets with proper boilerplate
- Testing cryptographic operations with validation
- Pre-commit validation workflow

## Available Commands

### `test` — Run Tests with Coverage
```bash
uv run pytest --cov=src/termvault --cov-report=term-missing --cov-report=html
```
- Runs all tests with coverage analysis
- Generates HTML report in `htmlcov/`
- **Target**: ≥80% coverage for `crypto.py` and `store.py`

### `lint` — Check Code Quality
```bash
uv run ruff check src/ tests/
```
- Checks for code style violations
- Reports errors and warnings
- Does not auto-fix (use `format` for that)

### `format` — Auto-format Code
```bash
uv run ruff format src/ tests/
```
- Auto-formats all Python files
- Line length: 100 characters
- Compatible with Black formatting

### `check` — Type Check
```bash
uv run mypy src/
```
- Runs strict type checking
- All functions must have type annotations
- No `Any` types in security-critical modules (`crypto.py`, `store.py`)

### `all` — Full Pre-commit Suite
Runs all checks in sequence:
1. Format code
2. Lint
3. Type check
4. Run tests with coverage

Stops on first failure.

### `widget <name>` — Create Textual Widget Boilerplate

Creates a new widget in `src/termvault/widgets/<name>.py` with:
- Proper imports (`from textual.widget import Widget`)
- Class with reactive attributes template
- Compose method skeleton
- Type hints and docstrings

Example:
```python
from textual.widget import Widget
from textual.reactive import reactive

class MyWidget(Widget):
    """Description of MyWidget."""
    
    # Reactive attributes
    selected: reactive[bool] = reactive(False)
    
    def compose(self):
        """Compose the widget's child widgets."""
        yield ...
```

### `screen <name>` — Create Textual Screen Boilerplate

Creates a new screen in `src/termvault/screens/<name>.py` with:
- Proper imports (`from textual.screen import Screen`)
- Keybindings skeleton
- Compose method
- Action handlers

Example:
```python
from textual.app import ComposeResult
from textual.screen import Screen
from textual.binding import Binding

class MyScreen(Screen):
    """Description of MyScreen."""
    
    BINDINGS = [
        Binding("escape", "cancel", "Cancel"),
    ]
    
    def compose(self) -> ComposeResult:
        """Compose the screen's widgets."""
        yield ...
    
    def action_cancel(self) -> None:
        """Handle cancel action."""
        self.dismiss()
```

## Security-Focused Testing

### Crypto Module Testing
When testing `crypto.py`, ensure:
- ✅ Key derivation uses Argon2id with correct parameters
- ✅ Fernet encryption/decryption round-trips correctly
- ✅ Invalid passwords produce different derived keys
- ✅ Same password + salt always produces same key (deterministic)
- ✅ No exceptions leak secret material in error messages

### Store Module Testing
When testing `store.py`, ensure:
- ✅ Double encryption: file-level + value-level
- ✅ Corrupted vault file doesn't crash, returns meaningful error
- ✅ Salt is stored in cleartext header (not secret)
- ✅ File permissions are restrictive (`0o600`)
- ✅ No plaintext secrets in temporary files or logs

## Workflow Examples

### Before Creating a Pull Request
```bash
uv run dev all
```

### During Development (Watch Mode)
```bash
# Terminal 1: Run TUI with dev console
uv run textual run --dev src/termvault/app.py

# Terminal 2: Run tests on save
uv run pytest-watch
```

### Adding a New Feature
1. Create widget/screen with boilerplate generator
2. Implement logic with type hints
3. Write tests (crypto/store modules: ≥80% coverage)
4. Run `dev all` before committing

## Development Tools Integration

### Textual Dev Console
Always use `textual run --dev` during development:
```bash
uv run textual run --dev src/termvault/app.py
```

In a separate terminal:
```bash
uv run textual console
```

This shows:
- Real-time logging output
- Widget tree inspection
- CSS live reloading
- Performance metrics

### Coverage Reports
After running tests, open the HTML coverage report:
```bash
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
```

Prioritize coverage for security-critical modules.

## Common Issues

### Async Test Failures
Textual is async. Use `@pytest.mark.asyncio` for widget tests:
```python
import pytest
from textual.app import App

@pytest.mark.asyncio
async def test_my_widget():
    async with App().run_test() as pilot:
        # Test async Textual app
        ...
```

### Type Errors in Tests
Use `# type: ignore` sparingly. Better: add proper type stubs or annotations.

### Clipboard Testing
`pyperclip` fails on headless CI. Mock it in tests:
```python
from unittest.mock import patch

@patch('pyperclip.copy')
def test_copy_value(mock_copy):
    # Test without actual clipboard
    ...
```

## Quality Gates

Before marking a feature complete:
- [ ] All tests pass
- [ ] Coverage ≥80% for crypto/store modules
- [ ] No linting errors
- [ ] No type errors
- [ ] No `print()` statements in production code
- [ ] Secret values never logged or displayed unmasked
- [ ] Textual dev console shows no errors during manual testing

---

*This skill automates Term Vault development workflows to maintain security and code quality.*
