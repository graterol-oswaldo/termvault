"""Cryptographic operations for Term Vault.

This module handles:
- Key derivation from master password using Argon2id
- Encryption/decryption using Fernet (AES-128-CBC + HMAC-SHA256)

Security requirements:
- Master password is NEVER stored
- Derived keys are cleared from memory on lock/quit
- All encryption uses cryptography library (no custom crypto)
- Timing-safe comparisons for password verification
"""

import os
from base64 import urlsafe_b64encode

from argon2.low_level import Type, hash_secret_raw
from cryptography.fernet import Fernet, InvalidToken


class CryptoError(Exception):
    """Base exception for cryptographic operations."""

    pass


class InvalidPasswordError(CryptoError):
    """Raised when password is invalid or decryption fails."""

    pass


class VaultCrypto:
    """Handles encryption, decryption, and key derivation for vaults.

    Uses:
    - Argon2id for key derivation (memory=65536 KB, iterations=3, parallelism=4)
    - Fernet for encryption (AES-128-CBC + HMAC-SHA256)
    """

    # Argon2id parameters (tuned for security vs. performance)
    ARGON2_TIME_COST = 3
    ARGON2_MEMORY_COST = 65536  # 64 MB
    ARGON2_PARALLELISM = 4
    ARGON2_HASH_LENGTH = 32  # 256 bits for Fernet key
    SALT_LENGTH = 16  # 128 bits

    @staticmethod
    def generate_salt() -> bytes:
        """Generate a cryptographically random salt.

        Returns:
            16 bytes of random data
        """
        return os.urandom(VaultCrypto.SALT_LENGTH)

    @staticmethod
    def derive_key(password: str, salt: bytes) -> bytes:
        """Derive an encryption key from a password using Argon2id.

        Args:
            password: Master password (never stored)
            salt: Random salt (stored with encrypted data, not secret)

        Returns:
            32-byte Fernet-compatible key

        Security notes:
            - Same password + salt always produces same key (deterministic)
            - Different salts produce different keys for same password
            - Key derivation is intentionally slow to resist brute force
        """
        # Derive raw key using Argon2id
        raw_key = hash_secret_raw(
            secret=password.encode("utf-8"),
            salt=salt,
            time_cost=VaultCrypto.ARGON2_TIME_COST,
            memory_cost=VaultCrypto.ARGON2_MEMORY_COST,
            parallelism=VaultCrypto.ARGON2_PARALLELISM,
            hash_len=VaultCrypto.ARGON2_HASH_LENGTH,
            type=Type.ID,  # Argon2id (hybrid mode)
        )

        # Fernet requires base64url-encoded 32-byte key
        return urlsafe_b64encode(raw_key)

    @staticmethod
    def encrypt(data: str, key: bytes) -> str:
        """Encrypt data using Fernet.

        Args:
            data: Plaintext string to encrypt
            key: 32-byte Fernet key (from derive_key)

        Returns:
            Base64-encoded ciphertext (includes HMAC)

        Security notes:
            - Uses AES-128-CBC with PKCS7 padding
            - Includes HMAC-SHA256 for authentication
            - Includes timestamp (Fernet default)
        """
        fernet = Fernet(key)
        ciphertext = fernet.encrypt(data.encode("utf-8"))
        return ciphertext.decode("utf-8")

    @staticmethod
    def decrypt(ciphertext: str, key: bytes) -> str:
        """Decrypt data using Fernet.

        Args:
            ciphertext: Base64-encoded Fernet ciphertext
            key: 32-byte Fernet key (from derive_key)

        Returns:
            Decrypted plaintext string

        Raises:
            InvalidPasswordError: If key is wrong or data is corrupted

        Security notes:
            - Validates HMAC before decrypting (prevents tampering)
            - Timing-safe HMAC comparison
            - No partial plaintext leak on failure
        """
        try:
            fernet = Fernet(key)
            plaintext = fernet.decrypt(ciphertext.encode("utf-8"))
            return plaintext.decode("utf-8")
        except InvalidToken as e:
            # Don't reveal whether it's wrong password vs. corrupted data
            raise InvalidPasswordError(
                "Failed to decrypt data. Password may be incorrect or data may be corrupted."
            ) from e
        except Exception as e:
            raise CryptoError(f"Decryption failed: {e}") from e


class ValueCrypto:
    """Handles encryption/decryption of individual register values.

    This provides a second layer of encryption for register values,
    in addition to the file-level encryption.
    """

    @staticmethod
    def encrypt_value(plaintext: str, key: bytes) -> str:
        """Encrypt a register value.

        Args:
            plaintext: The secret value to encrypt
            key: Derived Fernet key

        Returns:
            Encrypted value (base64-encoded Fernet ciphertext)
        """
        return VaultCrypto.encrypt(plaintext, key)

    @staticmethod
    def decrypt_value(ciphertext: str, key: bytes) -> str:
        """Decrypt a register value.

        Args:
            ciphertext: Encrypted value
            key: Derived Fernet key

        Returns:
            Decrypted plaintext value

        Raises:
            InvalidPasswordError: If decryption fails
        """
        return VaultCrypto.decrypt(ciphertext, key)
