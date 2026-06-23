"""Vault list widget showing all vaults."""

from textual.app import ComposeResult
from textual.message import Message
from textual.widget import Widget
from textual.widgets import ListItem, ListView, Static

from termvault.models import Vault


class VaultList(Widget):
    """Widget displaying a scrollable list of vaults."""

    DEFAULT_CSS = """
    VaultList {
        width: 100%;
        height: 100%;
    }

    VaultList .vault-item {
        padding: 0 1;
    }

    VaultList .vault-item:hover {
        background: $surface-alt;
    }

    VaultList ListView > ListItem.--highlight {
        background: $primary 30%;
    }

    VaultList .vault-name {
        text-style: bold;
        color: $text;
    }

    VaultList .vault-desc {
        color: $text-muted;
        text-style: italic;
    }

    VaultList .empty-state {
        text-align: center;
        color: $text-muted;
        padding: 2;
    }
    """

    class VaultSelected(Message):
        """Message sent when a vault is selected."""

        def __init__(self, vault: Vault) -> None:
            self.vault = vault
            super().__init__()

    def __init__(self, vaults: list[Vault]) -> None:
        """Initialize the vault list.

        Args:
            vaults: List of vaults to display
        """
        super().__init__()
        self.vaults = vaults

    def compose(self) -> ComposeResult:
        """Compose the vault list."""
        if not self.vaults:
            yield Static("Press 'n' to create your first vault", classes="empty-state")
        else:
            with ListView():
                for vault in self.vaults:
                    desc = f" — {vault.description}" if vault.description else ""
                    yield ListItem(
                        Static(f"🗃  {vault.name}{desc}", classes="vault-item"),
                        id=f"vault-{vault.id}",
                    )

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle vault selection."""
        # Extract vault ID from ListItem ID
        if event.item.id and event.item.id.startswith("vault-"):
            vault_id = event.item.id[6:]  # Remove "vault-" prefix
            for vault in self.vaults:
                if vault.id == vault_id:
                    self.post_message(self.VaultSelected(vault))
                    break

    def update_vaults(self, vaults: list[Vault]) -> None:
        """Update the list of vaults.

        Args:
            vaults: New list of vaults
        """
        self.vaults = vaults
        # Remove all children and recreate
        self.remove_children()
        for child in self.compose():
            self.mount(child)

    def select_first(self) -> None:
        """Select the first vault in the list."""
        if self.vaults:
            list_view = self.query_one(ListView)
            list_view.index = 0
