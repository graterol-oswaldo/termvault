"""Register form modal for creating and editing registers."""

from textual.app import ComposeResult
from textual.containers import Container, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, Static

from termvault.models import Register
from termvault.store import DuplicateNameError, VaultStore


class RegisterFormScreen(ModalScreen[Register | None]):
    """Modal screen for creating or editing a register.

    SECURITY: Uses Input(password=True) for value field by default.
    """

    DEFAULT_CSS = """
    RegisterFormScreen {
        align: center middle;
    }

    #register-form-dialog {
        width: 70;
        height: auto;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    #register-form-dialog .form-title {
        text-align: center;
        color: $primary;
        text-style: bold;
        margin-bottom: 1;
    }

    #register-form-dialog .field-label {
        color: $text-muted;
        margin-top: 1;
    }

    #register-form-dialog Input {
        margin-bottom: 1;
    }

    #register-form-dialog .error-message {
        color: $danger;
        text-align: center;
        height: auto;
        margin: 1 0;
    }

    #register-form-dialog .button-container {
        margin-top: 1;
        align: center middle;
    }

    #register-form-dialog Button {
        margin: 0 1;
    }

    #register-form-dialog .toggle-visibility {
        width: auto;
        margin-left: 1;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
    ]

    def __init__(
        self,
        store: VaultStore,
        vault_id: str,
        register: Register | None = None,
    ) -> None:
        """Initialize the register form.

        Args:
            store: VaultStore instance
            vault_id: ID of the parent vault
            register: Register to edit (None for create mode)
        """
        super().__init__()
        self.store = store
        self.vault_id = vault_id
        self.register = register
        self.is_edit = register is not None
        self.value_visible = False

    def compose(self) -> ComposeResult:
        """Compose the register form."""
        with Container(id="register-form-dialog"):
            title = "Edit Register" if self.is_edit else "Create New Register"
            yield Static(title, classes="form-title")

            # Name
            yield Label("Name", classes="field-label")
            yield Input(
                placeholder="e.g., github-token, database-password",
                id="name-input",
                value=self.register.name if self.register else "",
            )

            # Value (password input by default)
            yield Label("Value (secret)", classes="field-label")
            with Horizontal():
                # For edit mode, show placeholder instead of actual value for security
                placeholder = "Enter new value (leave empty to keep current)" if self.is_edit else "The secret value"
                yield Input(
                    placeholder=placeholder,
                    password=True,
                    id="value-input",
                )
                yield Button("👁", id="toggle-visibility", classes="toggle-visibility")

            # Description
            yield Label("Description (optional)", classes="field-label")
            yield Input(
                placeholder="Brief description",
                id="description-input",
                value=self.register.description if self.register else "",
            )

            # Tags
            yield Label("Tags (optional, comma-separated)", classes="field-label")
            tags_str = ", ".join(self.register.tags) if self.register and self.register.tags else ""
            yield Input(
                placeholder="e.g., api, production, aws",
                id="tags-input",
                value=tags_str,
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
        elif event.button.id == "toggle-visibility":
            self._toggle_value_visibility()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle Enter key in inputs (except value input for security)."""
        if event.input.id != "value-input":
            self._submit_form()

    def _toggle_value_visibility(self) -> None:
        """Toggle password visibility for the value input."""
        value_input = self.query_one("#value-input", Input)
        toggle_button = self.query_one("#toggle-visibility", Button)

        self.value_visible = not self.value_visible
        value_input.password = not self.value_visible
        toggle_button.label = "🙈" if self.value_visible else "👁"

    def _submit_form(self) -> None:
        """Validate and submit the form."""
        name_input = self.query_one("#name-input", Input)
        value_input = self.query_one("#value-input", Input)
        description_input = self.query_one("#description-input", Input)
        tags_input = self.query_one("#tags-input", Input)
        error_label = self.query_one("#error-message", Label)

        name = name_input.value.strip()
        value = value_input.value.strip()
        description = description_input.value.strip()
        tags_str = tags_input.value.strip()
        tags = [tag.strip() for tag in tags_str.split(",") if tag.strip()]

        # Validation
        if not name:
            error_label.update("❌ Name is required")
            name_input.focus()
            return

        if not self.is_edit and not value:
            error_label.update("❌ Value is required")
            value_input.focus()
            return

        try:
            if self.is_edit and self.register:
                # Update existing register
                self.register.name = name
                self.register.description = description
                self.register.tags = tags

                # Only update value if a new one was provided
                if value:
                    encrypted_value = self.store._encryption_key
                    if encrypted_value is None:
                        raise ValueError("Vault is locked")

                    from termvault.crypto import ValueCrypto
                    self.register.value = ValueCrypto.encrypt_value(value, encrypted_value)

                self.store.save()
                result = self.register
            else:
                # Create new register
                result = self.store.create_register(
                    vault_id=self.vault_id,
                    name=name,
                    value=value,
                    description=description,
                    tags=tags,
                )

            self.dismiss(result)

        except DuplicateNameError:
            error_label.update(f"❌ Register '{name}' already exists in this vault")
            name_input.focus()
        except Exception as e:
            error_label.update(f"❌ Error: {e}")

    def action_cancel(self) -> None:
        """Handle Escape key."""
        self.dismiss(None)
