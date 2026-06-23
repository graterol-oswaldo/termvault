"""Data models for Term Vault.

This module defines the core data structures:
- Vault: A container for organizing secrets
- Register: An individual secret entry within a vault
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import uuid4


@dataclass
class Vault:
    """A vault is a container for organizing related secrets."""

    id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    description: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict[str, Any]:
        """Convert vault to dictionary for serialization."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Vault":
        """Create a vault from a dictionary."""
        return cls(
            id=data["id"],
            name=data["name"],
            description=data.get("description", ""),
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
        )


@dataclass
class Register:
    """A register is an individual secret entry within a vault.

    Security note: The value field contains the encrypted secret.
    It should NEVER be logged, printed, or displayed in plaintext
    without explicit user action.
    """

    id: str = field(default_factory=lambda: str(uuid4()))
    vault_id: str = ""
    name: str = ""
    description: str = ""
    value: str = ""  # Encrypted value - NEVER log or print this
    tags: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict[str, Any]:
        """Convert register to dictionary for serialization."""
        return {
            "id": self.id,
            "vault_id": self.vault_id,
            "name": self.name,
            "description": self.description,
            "value": self.value,  # Already encrypted
            "tags": self.tags,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Register":
        """Create a register from a dictionary."""
        return cls(
            id=data["id"],
            vault_id=data["vault_id"],
            name=data["name"],
            description=data.get("description", ""),
            value=data["value"],  # Comes in encrypted
            tags=data.get("tags", []),
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
        )

    def __repr__(self) -> str:
        """String representation that NEVER reveals the value."""
        return (
            f"Register(id={self.id!r}, vault_id={self.vault_id!r}, "
            f"name={self.name!r}, tags={self.tags!r})"
        )
