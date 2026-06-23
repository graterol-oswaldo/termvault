"""Vault form modal for creating and editing vaults."""

from textual.app import ComposeResult
from textual.containers import Container, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, Static

from termvault.models import Vault
from termvault.store import DuplicateNameError, VaultStore


class VaultFormScreen(ModalScreen[Vault | None]):
    """Modal screen for creating or editing a vault."""

    DEFAULT_CSS = """
    VaultFormScreen {
        align: center middle;
    }

    #vault-form-dialog {
        width: 60;
        height: auto;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    #vault-form-dialog .form-title {
        text-align: center;
        color: $primary;
        text-style: bold;
        margin-bottom: 1;
    }

    #vault-form-dialog .field-label {
        color: $text-muted;
        margin-top: 1;
    }

    #vault-form-dialog Input {
        margin-bottom: 1;
    }

    #vault-form-dialog .error-message {
        color: $danger;
        text-align: center;
        height: auto;
        margin: 1 0;
    }

    #vault-form-dialog .button-container {
        margin-top: 1;
        align: center middle;
    }

    #vault-form-dialog Button {
        margin: 0 1;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
    ]

    def __init__(
        self, store: VaultStore, vault: Vault | None = None
    ) -> None:
        """Initialize the vault form.

        Args:
            store: VaultStore instance
            vault: Vault to edit (None for create mode)
        """
        super().__init__()
        self.store = store
        self.vault = vault
        self.is_edit = vault is not None

    def compose(self) -> ComposeResult:
        """Compose the vault form."""
        with Container(id="vault-form-dialog"):
            title = "Edit Vault" if self.is_edit else "Create New Vault"
            yield Static(title, classes="form-title")

            yield Label("Name", classes="field-label")
            yield Input(
                placeholder="e.g., Personal, Work, Infrastructure",
                id="name-input",
                value=self.vault.name if self.vault else "",
            )

            yield Label("Description (optional)", classes="field-label")
            yield Input(
                placeholder="Brief description of this vault",
                id="description-input",
                value=self.vault.description if self.vault else "",
            )

            yield Label("", id="error-message", classes="error-message")

            with Horizontal(classes="button-container"):
                label = "Update" if self.is_edit else "Create"
                yield Button(label, variant="primary", id="submit-button")
                yield Button("Cancel", variant="default", id="cancel-button")

    def on_mount(self) -> None:
        """Focus the name input when mounted."""
        self.query_one("#name-input", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "submit-button":
            self._submit_form()
        elif event.button.id == "cancel-button":
            self.dismiss(None)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle Enter key in any input."""
        self._submit_form()

    def _submit_form(self) -> None:
        """Validate and submit the form."""
        name_input = self.query_one("#name-input", Input)
        description_input = self.query_one("#description-input", Input)
        error_label = self.query_one("#error-message", Label)

        name = name_input.value.strip()
        description = description_input.value.strip()

        # Validation
        if not name:
            error_label.update("❌ Name is required")
            name_input.focus()
            return

        try:
            if self.is_edit and self.vault:
                # Update existing vault
                self.vault.name = name
                self.vault.description = description
                self.store.save()
                result = self.vault
            else:
                # Create new vault
                result = self.store.create_vault(name, description)

            self.dismiss(result)

        except DuplicateNameError:
            error_label.update(f"❌ Vault '{name}' already exists")
            name_input.focus()
        except Exception as e:
            error_label.update(f"❌ Error: {e}")

    def action_cancel(self) -> None:
        """Handle Escape key."""
        self.dismiss(None)
