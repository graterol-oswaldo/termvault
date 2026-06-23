"""Tests for cryptographic operations.

These tests are critical for security. They verify:
- Key derivation produces correct length and determinism
- Encryption/decryption round-trips correctly
- Invalid passwords produce different keys
- Corrupted data raises appropriate exceptions
- No partial plaintext leaks on failure
"""

import pytest

from termvault.crypto import (
    InvalidPasswordError,
    ValueCrypto,
    VaultCrypto,
)


class TestVaultCrypto:
    """Test the VaultCrypto class for vault-level encryption."""

    def test_generate_salt(self) -> None:
        """Salt generation produces correct length and is random."""
        salt1 = VaultCrypto.generate_salt()
        salt2 = VaultCrypto.generate_salt()

        assert len(salt1) == VaultCrypto.SALT_LENGTH
        assert len(salt2) == VaultCrypto.SALT_LENGTH
        assert salt1 != salt2  # Should be cryptographically random

    def test_derive_key_length(self) -> None:
        """Key derivation produces correct length for Fernet."""
        password = "test_password_123"
        salt = VaultCrypto.generate_salt()

        key = VaultCrypto.derive_key(password, salt)

        # Fernet requires base64url-encoded 32-byte key = 44 characters
        assert len(key) == 44

    def test_derive_key_deterministic(self) -> None:
        """Same password + salt always produces same key."""
        password = "my_master_password"
        salt = b"1234567890123456"  # Fixed salt for this test

        key1 = VaultCrypto.derive_key(password, salt)
        key2 = VaultCrypto.derive_key(password, salt)

        assert key1 == key2

    def test_derive_key_different_salts(self) -> None:
        """Different salts produce different keys for same password."""
        password = "my_master_password"
        salt1 = VaultCrypto.generate_salt()
        salt2 = VaultCrypto.generate_salt()

        key1 = VaultCrypto.derive_key(password, salt1)
        key2 = VaultCrypto.derive_key(password, salt2)

        assert key1 != key2

    def test_derive_key_different_passwords(self) -> None:
        """Different passwords produce different keys with same salt."""
        salt = VaultCrypto.generate_salt()
        password1 = "password1"
        password2 = "password2"

        key1 = VaultCrypto.derive_key(password1, salt)
        key2 = VaultCrypto.derive_key(password2, salt)

        assert key1 != key2

    def test_encrypt_decrypt_round_trip(self) -> None:
        """Encryption and decryption round-trip correctly."""
        password = "my_secure_password"
        salt = VaultCrypto.generate_salt()
        key = VaultCrypto.derive_key(password, salt)

        plaintext = "This is a secret message!"
        ciphertext = VaultCrypto.encrypt(plaintext, key)
        decrypted = VaultCrypto.decrypt(ciphertext, key)

        assert decrypted == plaintext
        assert ciphertext != plaintext  # Verify it's actually encrypted

    def test_encrypt_produces_different_ciphertext(self) -> None:
        """Same plaintext encrypted twice produces different ciphertext (IV randomization)."""
        password = "password"
        salt = VaultCrypto.generate_salt()
        key = VaultCrypto.derive_key(password, salt)

        plaintext = "same text"
        ciphertext1 = VaultCrypto.encrypt(plaintext, key)
        ciphertext2 = VaultCrypto.encrypt(plaintext, key)

        # Fernet includes a timestamp, so ciphertexts will differ
        # (Even with same plaintext and key)
        assert ciphertext1 != ciphertext2

    def test_decrypt_with_wrong_key_raises_error(self) -> None:
        """Decryption with wrong key raises InvalidPasswordError."""
        password1 = "correct_password"
        password2 = "wrong_password"
        salt = VaultCrypto.generate_salt()

        key1 = VaultCrypto.derive_key(password1, salt)
        key2 = VaultCrypto.derive_key(password2, salt)

        plaintext = "secret data"
        ciphertext = VaultCrypto.encrypt(plaintext, key1)

        with pytest.raises(InvalidPasswordError, match="Failed to decrypt"):
            VaultCrypto.decrypt(ciphertext, key2)

    def test_decrypt_corrupted_data_raises_error(self) -> None:
        """Decryption of corrupted data raises InvalidPasswordError."""
        password = "password"
        salt = VaultCrypto.generate_salt()
        key = VaultCrypto.derive_key(password, salt)

        corrupted_ciphertext = "this_is_not_valid_fernet_data"

        with pytest.raises(InvalidPasswordError, match="Failed to decrypt"):
            VaultCrypto.decrypt(corrupted_ciphertext, key)

    def test_decrypt_tampered_data_raises_error(self) -> None:
        """Decryption of tampered data raises error (HMAC validation)."""
        password = "password"
        salt = VaultCrypto.generate_salt()
        key = VaultCrypto.derive_key(password, salt)

        plaintext = "original data"
        ciphertext = VaultCrypto.encrypt(plaintext, key)

        # Tamper with the ciphertext (flip a byte)
        tampered = ciphertext[:-1] + ("Z" if ciphertext[-1] != "Z" else "A")

        with pytest.raises(InvalidPasswordError):
            VaultCrypto.decrypt(tampered, key)

    def test_encrypt_decrypt_unicode(self) -> None:
        """Encryption handles Unicode characters correctly."""
        password = "password"
        salt = VaultCrypto.generate_salt()
        key = VaultCrypto.derive_key(password, salt)

        plaintext = "Hello 世界 🔐 Émojis!"
        ciphertext = VaultCrypto.encrypt(plaintext, key)
        decrypted = VaultCrypto.decrypt(ciphertext, key)

        assert decrypted == plaintext

    def test_encrypt_decrypt_empty_string(self) -> None:
        """Empty string encryption round-trips correctly."""
        password = "password"
        salt = VaultCrypto.generate_salt()
        key = VaultCrypto.derive_key(password, salt)

        plaintext = ""
        ciphertext = VaultCrypto.encrypt(plaintext, key)
        decrypted = VaultCrypto.decrypt(ciphertext, key)

        assert decrypted == plaintext

    def test_encrypt_decrypt_long_text(self) -> None:
        """Long text encryption round-trips correctly."""
        password = "password"
        salt = VaultCrypto.generate_salt()
        key = VaultCrypto.derive_key(password, salt)

        plaintext = "A" * 10000  # 10KB of data
        ciphertext = VaultCrypto.encrypt(plaintext, key)
        decrypted = VaultCrypto.decrypt(ciphertext, key)

        assert decrypted == plaintext


class TestValueCrypto:
    """Test the ValueCrypto class for value-level encryption."""

    def test_encrypt_value_round_trip(self) -> None:
        """Value encryption/decryption works correctly."""
        password = "master_password"
        salt = VaultCrypto.generate_salt()
        key = VaultCrypto.derive_key(password, salt)

        plaintext_value = "sk_live_1234567890abcdef"
        encrypted = ValueCrypto.encrypt_value(plaintext_value, key)
        decrypted = ValueCrypto.decrypt_value(encrypted, key)

        assert decrypted == plaintext_value
        assert encrypted != plaintext_value

    def test_encrypt_value_with_wrong_key_raises_error(self) -> None:
        """Value decryption with wrong key raises error."""
        password1 = "correct"
        password2 = "wrong"
        salt = VaultCrypto.generate_salt()

        key1 = VaultCrypto.derive_key(password1, salt)
        key2 = VaultCrypto.derive_key(password2, salt)

        plaintext = "secret_token"
        encrypted = ValueCrypto.encrypt_value(plaintext, key1)

        with pytest.raises(InvalidPasswordError):
            ValueCrypto.decrypt_value(encrypted, key2)


class TestSecurityProperties:
    """Test security-critical properties of the crypto implementation."""

    def test_no_partial_plaintext_leak_on_wrong_password(self) -> None:
        """Wrong password doesn't leak partial plaintext."""
        password1 = "correct_password_very_long_to_ensure_no_prefix_match"
        password2 = "correct_password_very_long_to_ensure_different_suffix"
        salt = VaultCrypto.generate_salt()

        key1 = VaultCrypto.derive_key(password1, salt)
        key2 = VaultCrypto.derive_key(password2, salt)

        plaintext = "sensitive_data_that_should_never_leak"
        ciphertext = VaultCrypto.encrypt(plaintext, key1)

        # Attempting to decrypt with wrong password should raise exception
        # without revealing any part of the plaintext
        with pytest.raises(InvalidPasswordError) as exc_info:
            VaultCrypto.decrypt(ciphertext, key2)

        # Ensure error message doesn't contain plaintext
        error_message = str(exc_info.value)
        assert plaintext not in error_message

    def test_argon2_parameters_are_secure(self) -> None:
        """Verify Argon2 parameters meet security requirements."""
        # These values are from the spec and should not be weakened
        assert VaultCrypto.ARGON2_MEMORY_COST == 65536  # 64 MB
        assert VaultCrypto.ARGON2_TIME_COST == 3
        assert VaultCrypto.ARGON2_PARALLELISM == 4
        assert VaultCrypto.ARGON2_HASH_LENGTH == 32  # 256 bits

    def test_salt_length_is_secure(self) -> None:
        """Salt length should be at least 128 bits."""
        assert VaultCrypto.SALT_LENGTH >= 16  # 128 bits minimum
