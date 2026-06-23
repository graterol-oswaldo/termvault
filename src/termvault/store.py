"""Vault storage and persistence layer.

This module handles:
- Loading and saving the encrypted vault file
- Managing vaults and registers in memory
- Double encryption (file-level + value-level)
- Atomic file writes

Security requirements:
- File stored at $XDG_CONFIG_HOME/termvault/data.vault
- File permissions: 0o600 (user read/write only)
- Directory permissions: 0o700 (user access only)
- Atomic writes (temp file + rename)
- Double encryption: entire file + individual values
"""

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from termvault.crypto import InvalidPasswordError, ValueCrypto, VaultCrypto
from termvault.models import Register, Vault


class StoreError(Exception):
    """Base exception for store operations."""

    pass


class VaultNotFoundError(StoreError):
    """Raised when a vault is not found."""

    pass


class RegisterNotFoundError(StoreError):
    """Raised when a register is not found."""

    pass


class DuplicateNameError(StoreError):
    """Raised when a name already exists (vault or register)."""

    pass


class VaultStore:
    """Manages vault persistence and in-memory operations.

    Handles:
    - Loading/saving encrypted vault file
    - CRUD operations for vaults and registers
    - Double encryption (file + value level)
    - Atomic file writes with proper permissions
    """

    def __init__(self, vault_path: Path | None = None) -> None:
        """Initialize the vault store.

        Args:
            vault_path: Path to vault file. If None, uses default location.
        """
        if vault_path is None:
            vault_path = self._get_default_vault_path()

        self.vault_path = vault_path
        self.vaults: list[Vault] = []
        self.registers: list[Register] = []
        self._encryption_key: bytes | None = None
        self._salt: bytes | None = None

    @staticmethod
    def _get_default_vault_path() -> Path:
        """Get the default vault file path.

        Returns:
            Path to $XDG_CONFIG_HOME/termvault/data.vault
        """
        xdg_config = os.environ.get("XDG_CONFIG_HOME")
        if xdg_config:
            config_dir = Path(xdg_config) / "termvault"
        else:
            config_dir = Path.home() / ".config" / "termvault"

        return config_dir / "data.vault"

    def unlock(self, password: str) -> None:
        """Unlock the vault with a master password.

        On first run (no vault file), this initializes a new vault.
        On subsequent runs, this loads and decrypts the existing vault.

        Args:
            password: Master password

        Raises:
            InvalidPasswordError: If password is incorrect
            StoreError: If vault file is corrupted
        """
        if not self.vault_path.exists():
            # First run: initialize new vault
            self._init_new_vault(password)
        else:
            # Load existing vault
            self._load_vault(password)

    def _init_new_vault(self, password: str) -> None:
        """Initialize a new vault file with a password.

        Args:
            password: Master password to protect the vault
        """
        # Generate salt for key derivation
        self._salt = VaultCrypto.generate_salt()
        self._encryption_key = VaultCrypto.derive_key(password, self._salt)

        # Start with empty vaults and registers
        self.vaults = []
        self.registers = []

        # Create directory with restrictive permissions
        self.vault_path.parent.mkdir(parents=True, exist_ok=True)
        os.chmod(self.vault_path.parent, 0o700)

        # Save the empty vault
        self.save()

    def _load_vault(self, password: str) -> None:
        """Load and decrypt an existing vault file.

        Args:
            password: Master password

        Raises:
            InvalidPasswordError: If password is incorrect
            StoreError: If file is corrupted
        """
        try:
            with open(self.vault_path, "rb") as f:
                file_data = f.read()

            # Parse the vault file structure:
            # First 16 bytes: salt
            # Remaining bytes: encrypted JSON
            if len(file_data) < 16:
                raise StoreError("Vault file is corrupted (too small)")

            self._salt = file_data[:16]
            encrypted_data = file_data[16:].decode("utf-8")

            # Derive key from password and salt
            self._encryption_key = VaultCrypto.derive_key(password, self._salt)

            # Decrypt the vault data
            decrypted_json = VaultCrypto.decrypt(encrypted_data, self._encryption_key)
            data = json.loads(decrypted_json)

            # Load vaults and registers
            self.vaults = [Vault.from_dict(v) for v in data.get("vaults", [])]
            self.registers = [Register.from_dict(r) for r in data.get("registers", [])]

        except InvalidPasswordError:
            raise
        except Exception as e:
            raise StoreError(f"Failed to load vault: {e}") from e

    def save(self) -> None:
        """Save the vault to disk with encryption.

        Uses atomic writes (temp file + rename) to prevent corruption.
        Sets restrictive file permissions (0o600).

        Raises:
            StoreError: If save fails
        """
        if self._encryption_key is None or self._salt is None:
            raise StoreError("Vault not unlocked (call unlock() first)")

        try:
            # Prepare data for serialization
            data = {
                "vaults": [v.to_dict() for v in self.vaults],
                "registers": [r.to_dict() for r in self.registers],
            }

            # Serialize to JSON
            json_data = json.dumps(data, indent=2)

            # Encrypt the JSON
            encrypted_data = VaultCrypto.encrypt(json_data, self._encryption_key)

            # Atomic write: write to temp file, then rename
            fd, temp_path = tempfile.mkstemp(
                dir=self.vault_path.parent, prefix=".vault_tmp_", suffix=".tmp"
            )

            try:
                # Write salt + encrypted data
                with os.fdopen(fd, "wb") as f:
                    f.write(self._salt)
                    f.write(encrypted_data.encode("utf-8"))

                # Set restrictive permissions on temp file
                os.chmod(temp_path, 0o600)

                # Atomic rename
                os.rename(temp_path, self.vault_path)

            except Exception:
                # Clean up temp file on error
                try:
                    os.unlink(temp_path)
                except Exception:
                    pass
                raise

        except Exception as e:
            raise StoreError(f"Failed to save vault: {e}") from e

    def lock(self) -> None:
        """Lock the vault and clear sensitive data from memory."""
        self._encryption_key = None
        self._salt = None
        self.vaults = []
        self.registers = []

    def is_locked(self) -> bool:
        """Check if the vault is currently locked."""
        return self._encryption_key is None

    # Vault operations

    def create_vault(self, name: str, description: str = "") -> Vault:
        """Create a new vault.

        Args:
            name: Unique vault name
            description: Optional description

        Returns:
            The created vault

        Raises:
            DuplicateNameError: If a vault with this name already exists
        """
        if any(v.name == name for v in self.vaults):
            raise DuplicateNameError(f"Vault '{name}' already exists")

        vault = Vault(name=name, description=description)
        self.vaults.append(vault)
        self.save()
        return vault

    def get_vault_by_id(self, vault_id: str) -> Vault:
        """Get a vault by ID.

        Args:
            vault_id: Vault UUID

        Returns:
            The vault

        Raises:
            VaultNotFoundError: If vault not found
        """
        for vault in self.vaults:
            if vault.id == vault_id:
                return vault
        raise VaultNotFoundError(f"Vault with ID '{vault_id}' not found")

    def get_vault_by_name(self, name: str) -> Vault:
        """Get a vault by name.

        Args:
            name: Vault name

        Returns:
            The vault

        Raises:
            VaultNotFoundError: If vault not found
        """
        for vault in self.vaults:
            if vault.name == name:
                return vault
        raise VaultNotFoundError(f"Vault '{name}' not found")

    def delete_vault(self, vault_id: str) -> None:
        """Delete a vault and all its registers.

        Args:
            vault_id: Vault UUID

        Raises:
            VaultNotFoundError: If vault not found
        """
        _ = self.get_vault_by_id(vault_id)  # Validate vault exists

        # Delete all registers in this vault
        self.registers = [r for r in self.registers if r.vault_id != vault_id]

        # Delete the vault
        self.vaults = [v for v in self.vaults if v.id != vault_id]

        self.save()

    # Register operations

    def create_register(
        self, vault_id: str, name: str, value: str, description: str = "", tags: list[str] | None = None
    ) -> Register:
        """Create a new register with encrypted value.

        Args:
            vault_id: Parent vault ID
            name: Register name (unique within vault)
            value: Plaintext secret value (will be encrypted)
            description: Optional description
            tags: Optional list of tags

        Returns:
            The created register (with encrypted value)

        Raises:
            VaultNotFoundError: If vault not found
            DuplicateNameError: If register name exists in this vault
        """
        if self._encryption_key is None:
            raise StoreError("Vault not unlocked")

        # Verify vault exists
        self.get_vault_by_id(vault_id)

        # Check for duplicate name within this vault
        if any(r.name == name and r.vault_id == vault_id for r in self.registers):
            raise DuplicateNameError(f"Register '{name}' already exists in this vault")

        # Encrypt the value
        encrypted_value = ValueCrypto.encrypt_value(value, self._encryption_key)

        register = Register(
            vault_id=vault_id,
            name=name,
            value=encrypted_value,
            description=description,
            tags=tags or [],
        )

        self.registers.append(register)
        self.save()
        return register

    def get_register_value(self, register_id: str) -> str:
        """Get the decrypted value of a register.

        Args:
            register_id: Register UUID

        Returns:
            Decrypted plaintext value

        Raises:
            RegisterNotFoundError: If register not found
            StoreError: If vault is locked
        """
        if self._encryption_key is None:
            raise StoreError("Vault not unlocked")

        register = self.get_register_by_id(register_id)
        return ValueCrypto.decrypt_value(register.value, self._encryption_key)

    def get_register_by_id(self, register_id: str) -> Register:
        """Get a register by ID.

        Args:
            register_id: Register UUID

        Returns:
            The register (with encrypted value)

        Raises:
            RegisterNotFoundError: If register not found
        """
        for register in self.registers:
            if register.id == register_id:
                return register
        raise RegisterNotFoundError(f"Register with ID '{register_id}' not found")

    def get_registers_by_vault(self, vault_id: str) -> list[Register]:
        """Get all registers in a vault.

        Args:
            vault_id: Vault UUID

        Returns:
            List of registers (with encrypted values)
        """
        return [r for r in self.registers if r.vault_id == vault_id]

    def delete_register(self, register_id: str) -> None:
        """Delete a register.

        Args:
            register_id: Register UUID

        Raises:
            RegisterNotFoundError: If register not found
        """
        _ = self.get_register_by_id(register_id)  # Validate register exists
        self.registers = [r for r in self.registers if r.id != register_id]
        self.save()
