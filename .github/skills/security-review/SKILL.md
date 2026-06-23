---
name: security-review
description: 'Security review checklist for Term Vault password manager. Use when implementing crypto, storage, UI that handles secrets, clipboard operations, or reviewing code for security vulnerabilities.'
argument-hint: 'crypto|storage|ui|clipboard|full'
---

# Term Vault Security Review

Comprehensive security review checklist for Term Vault, a password manager where security is paramount.

## When to Use

- Implementing or reviewing cryptographic code (`crypto.py`)
- Adding or modifying vault storage logic (`store.py`)
- Creating UI components that display or handle secret values
- Implementing clipboard operations
- Before merging PRs that touch security-critical paths
- Incident response (suspected secret leak)

## Review Scope

Pass an argument to focus the review:
- `crypto` — Cryptographic implementation only
- `storage` — Persistence and encryption at rest
- `ui` — User interface and value display logic
- `clipboard` — Clipboard copy operations
- `full` — Complete security audit (default)

---

## 1. Cryptographic Implementation Review

**Scope**: `src/termvault/crypto.py`

### Key Derivation (Argon2id)
- [ ] Uses `argon2-cffi` library (not custom implementation)
- [ ] Parameters: `memory_cost=65536`, `time_cost=3`, `parallelism=4`
- [ ] Salt is cryptographically random (`os.urandom(16)` minimum)
- [ ] Salt is stored alongside encrypted data (salt is not secret)
- [ ] Same password + salt always produces same key (deterministic)
- [ ] Different salts produce different keys for same password
- [ ] Key derivation function never logs or prints input/output

### Encryption (Fernet)
- [ ] Uses `cryptography.fernet.Fernet` (not custom crypto)
- [ ] Fernet key is exactly 32 bytes (derived from Argon2id)
- [ ] Encryption uses `Fernet.encrypt()` (includes HMAC-SHA256)
- [ ] Decryption validates HMAC before decrypting (prevents tampering)
- [ ] No `try: decrypt() except: return None` patterns (timing attacks)
- [ ] Encrypted data includes timestamp (Fernet default)

### Error Handling
- [ ] Decryption failures never leak partial plaintext
- [ ] Exception messages don't reveal key material or plaintext
- [ ] Invalid password produces same error as corrupted file (timing-safe)
- [ ] No `print()` or `log.debug()` of secrets in exception handlers

### Test Coverage
- [ ] Round-trip encryption/decryption tests
- [ ] Invalid password produces different key
- [ ] Corrupted ciphertext raises `InvalidToken` exception
- [ ] Known test vectors (if available) validate implementation
- [ ] Coverage ≥80% for `crypto.py`

---

## 2. Storage Security Review

**Scope**: `src/termvault/store.py`

### Double Encryption
- [ ] Entire vault file encrypted with master password-derived key
- [ ] Each register's `value` field additionally encrypted within JSON
- [ ] Even if file encryption is broken, individual values remain encrypted
- [ ] Salt for file encryption stored in cleartext header (not secret)

### File Handling
- [ ] Vault file path: `$XDG_CONFIG_HOME/termvault/data.vault`
- [ ] Directory created with `0o700` permissions (user-only access)
- [ ] File created with `0o600` permissions (user read/write only)
- [ ] File written atomically (write to temp, then rename)
- [ ] No plaintext secrets in temporary files
- [ ] Temp files cleaned up even if exception occurs

### Data Validation
- [ ] JSON schema validated before saving
- [ ] UUID fields validated as proper UUID4 format
- [ ] Timestamps are ISO 8601 format
- [ ] No SQL injection vectors (not using SQL, but check JSON escaping)

### Session Management
- [ ] Master password never stored (even in memory longer than needed)
- [ ] Derived key cleared from memory on lock/quit
- [ ] Lock action returns to unlock screen without exiting app
- [ ] No password in process arguments (`ps aux` safe)

### Test Coverage
- [ ] Save and load round-trip test
- [ ] Corrupted vault file returns meaningful error
- [ ] File permissions verified in tests
- [ ] Double encryption verified (file + value level)
- [ ] Coverage ≥80% for `store.py`

---

## 3. UI Security Review

**Scope**: `src/termvault/screens/`, `src/termvault/widgets/`

### Value Display — The Most Critical Check

**In List Views** (vault list, register list):
- [ ] Secret values NEVER appear in list rows
- [ ] Only non-sensitive metadata shown (name, tags, description excerpt)
- [ ] No `str(register.value)` anywhere in list rendering code
- [ ] No `repr()` or `{value}` in f-strings for lists

**In Detail Panel** (`register_detail.py`):
- [ ] Default state: value rendered as `🔒 ••••••••`
- [ ] Hidden value uses `--secret-mask` colour (`#F59E0B` amber)
- [ ] Revealed value prefixed with `⚠ ` warning symbol
- [ ] Revealed value uses `--danger` colour (`#EF4444` red)
- [ ] Toggle keybind (`v`) to show/hide
- [ ] Reveal state resets when selecting different register

**Input Widgets** (forms for create/edit):
- [ ] All value input fields use `Input(password=True)`
- [ ] Password mode can be toggled (show/hide button)
- [ ] Form submission doesn't echo value to console
- [ ] Tab completion disabled for password fields

### Terminal Scrollback Protection
- [ ] No `print(register.value)` anywhere
- [ ] No `console.print()` or `rich.print()` of secrets
- [ ] Textual's `log()` never called with secret values
- [ ] Exception tracebacks don't expose secrets in string repr

### Confirm Dialogs
- [ ] Delete operations require confirmation
- [ ] Confirmation message doesn't display the secret being deleted
- [ ] Uses generic message: "Delete 'github-token'?" not "Delete 'sk_live_...'?"

---

## 4. Clipboard Security Review

**Scope**: Clipboard copy operations (any code calling `pyperclip.copy()`)

### Copy Operation
- [ ] `pyperclip.copy(register.value)` NEVER displays value on screen
- [ ] No console output during copy operation
- [ ] Confirmation toast is non-revealing: `"[name] copied"`, not `"Copied: sk_live_..."`
- [ ] Copy action triggered by `Enter` or `c` keybind in detail panel
- [ ] Copy works even when value is in hidden state (no need to reveal first)

### Auto-clear Mechanism
- [ ] Clipboard cleared after 30 seconds
- [ ] Timer starts immediately after copy
- [ ] Timer cancelled if app quits before 30 seconds
- [ ] User notified when clipboard is cleared (subtle toast)
- [ ] Copying a different value resets the 30-second timer

### Fallback for Headless Environments
- [ ] Catches `pyperclip.PyperclipException` gracefully
- [ ] On clipboard error, shows value in ephemeral tooltip/modal instead
- [ ] Tooltip requires explicit dismiss (not accidental exposure)
- [ ] Error message helpful: "Clipboard unavailable, value shown below"

---

## 5. CLI Security Review

**Scope**: `src/termvault/cli.py`

### Command-line Arguments
- [ ] Master password NEVER passed as CLI argument
- [ ] No `--password` flag exists (prevents shell history leak)
- [ ] Headless commands (`termv copy`) prompt interactively for password
- [ ] Interactive prompt uses `getpass()` or Textual's password input
- [ ] No `TERMVAULT_PASSWORD` environment variable (env vars leak too)

### Headless Output
- [ ] `termv list-vaults` only shows vault names (no secrets)
- [ ] `termv list-registers` only shows register names (no values)
- [ ] `termv copy` copies to clipboard silently (no terminal output)
- [ ] Error messages don't leak partial secrets

---

## 6. Code Audit Patterns

### Dangerous Patterns to Search For

Run these grep commands on the codebase:

```bash
# Find print() statements (should be zero in src/termvault/)
grep -r "print(" src/termvault/

# Find potential secret logging
grep -rE "(log|print).*\.value" src/termvault/

# Find password fields without password=True
grep -r "Input(" src/termvault/ | grep -v "password=True"

# Find f-strings with value field (potential leak)
grep -rE 'f["\047].*\{.*value.*\}' src/termvault/

# Find exception handlers that might leak secrets
grep -A 3 "except.*:" src/termvault/ | grep -E "(print|log|value)"
```

### Safe Patterns

✅ **Correct value handling**:
```python
# Hidden display
value_display = "🔒 ••••••••" if not revealed else f"⚠  {register.value}"

# Clipboard copy without display
pyperclip.copy(register.value)
self.notify(f"{register.name} copied to clipboard")

# Password input
password = Input(password=True, placeholder="Master password")
```

❌ **Unsafe patterns**:
```python
# NEVER do this
print(f"Copying {register.value}")  # Leaks to terminal
log.debug(f"Value: {register.value}")  # Leaks to logs
raise ValueError(f"Invalid value: {value}")  # Leaks in traceback
```

---

## 7. Penetration Testing Checklist

### Manual Tests

1. **Terminal Scrollback Test**:
   - Perform all operations (unlock, view, copy, edit)
   - Scroll terminal buffer back
   - Verify no plaintext secrets visible

2. **Process Arguments Test**:
   ```bash
   # While app is running, check process args
   ps aux | grep termv
   # Should NOT show master password or any secrets
   ```

3. **File Permissions Test**:
   ```bash
   ls -la ~/.config/termvault/
   # data.vault should be -rw------- (600)
   ```

4. **Memory Dump Test** (advanced):
   - Unlock vault, reveal a value
   - Lock session
   - Verify derived key is cleared (not in heap)

5. **Clipboard Persistence Test**:
   - Copy a value
   - Wait 31 seconds
   - Paste from clipboard
   - Should be empty or show different content

---

## 8. Security Incident Response

If a secret leak is suspected:

1. **Identify scope**:
   - Which module leaked? (crypto, store, ui, clipboard)
   - What was exposed? (master password, derived key, vault values)
   - Where? (terminal, logs, clipboard, process args, files)

2. **Immediate mitigation**:
   - Clear terminal scrollback: `clear && printf '\033[3J'`
   - Clear clipboard: `pbcopy < /dev/null` (macOS) or `xclip -i /dev/null` (Linux)
   - Close all terminal sessions where secret was visible

3. **Code fix**:
   - Remove print/log statements
   - Add `password=True` to Input widgets
   - Use value masking in displays

4. **Verify fix**:
   - Run full security review (this checklist)
   - Grep codebase for dangerous patterns (section 6)
   - Manual penetration tests (section 7)

5. **User communication**:
   - If user-facing, document in CHANGELOG
   - If severe, recommend rotating exposed secrets

---

## Pre-Merge Security Checklist

Before merging any PR to `main`:

- [ ] All automated checks passed (pre-commit hook)
- [ ] Security review completed for relevant scope
- [ ] No new `print()` statements in production code
- [ ] All secret-handling code uses proper masking
- [ ] Tests verify security properties (not just functionality)
- [ ] Code reviewer confirmed no security regressions

---

## Quick Reference: Security Requirements

1. ✅ Master password never stored
2. ✅ Values hidden by default (`••••••••`)
3. ✅ Clipboard copy without display
4. ✅ Auto-clear clipboard after 30 seconds
5. ✅ Session lock clears derived key
6. ✅ No shell history leakage
7. ✅ Double encryption (file + value)

**When in doubt: If it feels like it might leak a secret, it probably will. Ask for review.**

---

*This skill provides a comprehensive security review framework for Term Vault. Use it frequently during development of any security-critical features.*
