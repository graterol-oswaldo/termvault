"""Tests for vault storage and persistence.

These tests verify:
- Vault file creation and loading
- Double encryption (file + value level)
- Atomic file writes
- File permissions
- CRUD operations for vaults and registers
- Error handling
"""

from pathlib import Path

import pytest

from termvault.crypto import InvalidPasswordError
from termvault.store import (
    DuplicateNameError,
    RegisterNotFoundError,
    StoreError,
    VaultNotFoundError,
    VaultStore,
)


@pytest.fixture
def temp_vault_path(tmp_path: Path) -> Path:
    """Create a temporary vault file path."""
    return tmp_path / "test.vault"


@pytest.fixture
def store(temp_vault_path: Path) -> VaultStore:
    """Create a VaultStore instance with a temporary path."""
    return VaultStore(vault_path=temp_vault_path)


class TestVaultInitialization:
    """Test vault initialization and unlocking."""

    def test_new_vault_initialization(self, store: VaultStore, temp_vault_path: Path) -> None:
        """First unlock creates a new vault file."""
        password = "test_password_123"

        assert not temp_vault_path.exists()

        store.unlock(password)

        assert temp_vault_path.exists()
        assert len(store.vaults) == 0
        assert len(store.registers) == 0
        assert not store.is_locked()

    def test_vault_file_permissions(self, store: VaultStore, temp_vault_path: Path) -> None:
        """Vault file is created with restrictive permissions (0o600)."""
        password = "test_password"
        store.unlock(password)

        # Check file permissions (user read/write only)
        file_stat = temp_vault_path.stat()
        file_mode = file_stat.st_mode & 0o777

        assert file_mode == 0o600

    def test_directory_permissions(self, store: VaultStore, temp_vault_path: Path) -> None:
        """Vault directory is created with restrictive permissions (0o700)."""
        password = "test_password"
        store.unlock(password)

        # Check directory permissions
        dir_stat = temp_vault_path.parent.stat()
        dir_mode = dir_stat.st_mode & 0o777

        assert dir_mode == 0o700

    def test_load_existing_vault(self, store: VaultStore, temp_vault_path: Path) -> None:
        """Existing vault can be loaded with correct password."""
        password = "my_password"

        # Create and save a vault
        store.unlock(password)
        _vault = store.create_vault("test_vault", "Test description")

        # Create a new store instance and load
        store2 = VaultStore(vault_path=temp_vault_path)
        store2.unlock(password)

        assert len(store2.vaults) == 1
        assert store2.vaults[0].name == "test_vault"
        assert store2.vaults[0].description == "Test description"

    def test_unlock_with_wrong_password_raises_error(
        self, store: VaultStore, temp_vault_path: Path
    ) -> None:
        """Loading with wrong password raises InvalidPasswordError."""
        correct_password = "correct_password"
        wrong_password = "wrong_password"

        # Create vault with correct password
        store.unlock(correct_password)
        store.create_vault("test")
        store.save()

        # Try to load with wrong password
        store2 = VaultStore(vault_path=temp_vault_path)
        with pytest.raises(InvalidPasswordError):
            store2.unlock(wrong_password)

    def test_lock_clears_sensitive_data(self, store: VaultStore) -> None:
        """Locking the vault clears sensitive data from memory."""
        password = "password"
        store.unlock(password)
        store.create_vault("test_vault")

        assert not store.is_locked()
        assert len(store.vaults) > 0

        store.lock()

        assert store.is_locked()
        assert len(store.vaults) == 0
        assert len(store.registers) == 0


class TestVaultOperations:
    """Test CRUD operations for vaults."""

    def test_create_vault(self, store: VaultStore) -> None:
        """Creating a vault works correctly."""
        store.unlock("password")

        vault = store.create_vault("my_vault", "Description here")

        assert vault.name == "my_vault"
        assert vault.description == "Description here"
        assert vault.id  # UUID generated
        assert len(store.vaults) == 1

    def test_create_duplicate_vault_raises_error(self, store: VaultStore) -> None:
        """Creating a vault with duplicate name raises error."""
        store.unlock("password")
        store.create_vault("duplicate")

        with pytest.raises(DuplicateNameError, match="duplicate"):
            store.create_vault("duplicate")

    def test_get_vault_by_id(self, store: VaultStore) -> None:
        """Getting vault by ID works."""
        store.unlock("password")
        vault = store.create_vault("test")

        retrieved = store.get_vault_by_id(vault.id)

        assert retrieved.id == vault.id
        assert retrieved.name == "test"

    def test_get_vault_by_name(self, store: VaultStore) -> None:
        """Getting vault by name works."""
        store.unlock("password")
        vault = store.create_vault("test_vault")

        retrieved = store.get_vault_by_name("test_vault")

        assert retrieved.id == vault.id

    def test_get_nonexistent_vault_raises_error(self, store: VaultStore) -> None:
        """Getting a non-existent vault raises error."""
        store.unlock("password")

        with pytest.raises(VaultNotFoundError):
            store.get_vault_by_id("nonexistent_id")

        with pytest.raises(VaultNotFoundError):
            store.get_vault_by_name("nonexistent_name")

    def test_delete_vault(self, store: VaultStore) -> None:
        """Deleting a vault works."""
        store.unlock("password")
        vault = store.create_vault("to_delete")

        store.delete_vault(vault.id)

        assert len(store.vaults) == 0

        with pytest.raises(VaultNotFoundError):
            store.get_vault_by_id(vault.id)

    def test_delete_vault_deletes_registers(self, store: VaultStore) -> None:
        """Deleting a vault also deletes all its registers."""
        store.unlock("password")
        vault = store.create_vault("test_vault")
        store.create_register(vault.id, "register1", "secret1")
        store.create_register(vault.id, "register2", "secret2")

        assert len(store.registers) == 2

        store.delete_vault(vault.id)

        assert len(store.registers) == 0


class TestRegisterOperations:
    """Test CRUD operations for registers."""

    def test_create_register(self, store: VaultStore) -> None:
        """Creating a register encrypts the value."""
        store.unlock("password")
        vault = store.create_vault("test_vault")

        plaintext_value = "my_secret_token_123"
        register = store.create_register(
            vault.id, "github-token", plaintext_value, "My GitHub PAT", ["api", "github"]
        )

        assert register.name == "github-token"
        assert register.description == "My GitHub PAT"
        assert register.tags == ["api", "github"]
        assert register.vault_id == vault.id

        # Value should be encrypted (not plaintext)
        assert register.value != plaintext_value
        assert len(register.value) > len(plaintext_value)

    def test_get_register_value_decrypts(self, store: VaultStore) -> None:
        """Getting register value returns decrypted plaintext."""
        store.unlock("password")
        vault = store.create_vault("test_vault")

        plaintext = "sk_live_1234567890abcdef"
        register = store.create_register(vault.id, "stripe-key", plaintext)

        decrypted_value = store.get_register_value(register.id)

        assert decrypted_value == plaintext

    def test_create_duplicate_register_in_vault_raises_error(self, store: VaultStore) -> None:
        """Creating a register with duplicate name in same vault raises error."""
        store.unlock("password")
        vault = store.create_vault("test_vault")

        store.create_register(vault.id, "duplicate", "value1")

        with pytest.raises(DuplicateNameError, match="duplicate"):
            store.create_register(vault.id, "duplicate", "value2")

    def test_same_name_in_different_vaults_allowed(self, store: VaultStore) -> None:
        """Same register name allowed in different vaults."""
        store.unlock("password")
        vault1 = store.create_vault("vault1")
        vault2 = store.create_vault("vault2")

        register1 = store.create_register(vault1.id, "same_name", "value1")
        register2 = store.create_register(vault2.id, "same_name", "value2")

        assert register1.name == register2.name
        assert register1.vault_id != register2.vault_id

    def test_get_register_by_id(self, store: VaultStore) -> None:
        """Getting register by ID works."""
        store.unlock("password")
        vault = store.create_vault("test_vault")
        register = store.create_register(vault.id, "test", "secret")

        retrieved = store.get_register_by_id(register.id)

        assert retrieved.id == register.id
        assert retrieved.name == "test"

    def test_get_registers_by_vault(self, store: VaultStore) -> None:
        """Getting all registers in a vault works."""
        store.unlock("password")
        vault1 = store.create_vault("vault1")
        vault2 = store.create_vault("vault2")

        store.create_register(vault1.id, "r1", "v1")
        store.create_register(vault1.id, "r2", "v2")
        store.create_register(vault2.id, "r3", "v3")

        vault1_registers = store.get_registers_by_vault(vault1.id)
        vault2_registers = store.get_registers_by_vault(vault2.id)

        assert len(vault1_registers) == 2
        assert len(vault2_registers) == 1

    def test_delete_register(self, store: VaultStore) -> None:
        """Deleting a register works."""
        store.unlock("password")
        vault = store.create_vault("test_vault")
        register = store.create_register(vault.id, "to_delete", "secret")

        store.delete_register(register.id)

        assert len(store.registers) == 0

        with pytest.raises(RegisterNotFoundError):
            store.get_register_by_id(register.id)


class TestDoubleEncryption:
    """Test double encryption (file + value level)."""

    def test_value_encrypted_within_file(self, store: VaultStore, temp_vault_path: Path) -> None:
        """Register values are encrypted within the encrypted file."""
        password = "password"
        store.unlock(password)
        vault = store.create_vault("test_vault")

        secret_value = "my_super_secret_token_12345"
        register = store.create_register(vault.id, "test", secret_value)

        # Read the raw vault file
        with open(temp_vault_path, "rb") as f:
            raw_file_data = f.read()

        # The plaintext secret should NOT appear in the file
        assert secret_value.encode() not in raw_file_data

        # The register's encrypted value should also NOT appear in plaintext
        # (because the entire file is encrypted)
        assert register.value.encode() not in raw_file_data

    def test_double_encryption_round_trip(
        self, store: VaultStore, temp_vault_path: Path
    ) -> None:
        """Double encryption (file + value) round-trips correctly."""
        password = "password"
        store.unlock(password)
        vault = store.create_vault("test_vault")

        secret = "my_secret_value"
        register = store.create_register(vault.id, "test", secret)

        # Reload from disk
        store2 = VaultStore(vault_path=temp_vault_path)
        store2.unlock(password)

        retrieved_register = store2.get_register_by_id(register.id)
        decrypted_value = store2.get_register_value(retrieved_register.id)

        assert decrypted_value == secret


class TestAtomicWrites:
    """Test atomic file writes and error handling."""

    def test_save_and_reload(self, store: VaultStore, temp_vault_path: Path) -> None:
        """Save and reload round-trips correctly."""
        password = "password"
        store.unlock(password)

        # Create multiple vaults and registers
        vault1 = store.create_vault("vault1", "First vault")
        vault2 = store.create_vault("vault2", "Second vault")
        store.create_register(vault1.id, "r1", "secret1", "Desc1", ["tag1"])
        store.create_register(vault2.id, "r2", "secret2", "Desc2", ["tag2", "tag3"])

        # Reload from disk
        store2 = VaultStore(vault_path=temp_vault_path)
        store2.unlock(password)

        assert len(store2.vaults) == 2
        assert len(store2.registers) == 2

        assert store2.vaults[0].name == "vault1"
        assert store2.vaults[1].name == "vault2"

        assert store2.get_register_value(store2.registers[0].id) == "secret1"
        assert store2.get_register_value(store2.registers[1].id) == "secret2"

    def test_save_without_unlock_raises_error(self, store: VaultStore) -> None:
        """Saving without unlocking raises error."""
        with pytest.raises(StoreError, match="not unlocked"):
            store.save()


class TestSecurityProperties:
    """Test security-critical properties of the store."""

    def test_register_repr_does_not_leak_value(self, store: VaultStore) -> None:
        """Register __repr__ doesn't reveal the encrypted value."""
        store.unlock("password")
        vault = store.create_vault("test")
        register = store.create_register(vault.id, "secret_name", "secret_value")

        repr_string = repr(register)

        # repr should not contain the encrypted or plaintext value
        assert "secret_value" not in repr_string
        assert register.value not in repr_string

        # Should contain safe fields
        assert "secret_name" in repr_string

    def test_salt_stored_in_cleartext(self, store: VaultStore, temp_vault_path: Path) -> None:
        """Salt is stored in cleartext at the beginning of the file."""
        password = "password"
        store.unlock(password)
        store.save()

        # Read the raw file
        with open(temp_vault_path, "rb") as f:
            file_data = f.read()

        # First 16 bytes should be the salt
        salt_from_file = file_data[:16]

        assert len(salt_from_file) == 16
        assert salt_from_file == store._salt
