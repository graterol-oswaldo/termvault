"""Unlock screen for entering master password."""

from textual.app import ComposeResult
from textual.containers import Container
from textual.screen import Screen
from textual.widgets import Button, Input, Label, Static

from termvault.crypto import InvalidPasswordError
from termvault.store import VaultStore


class UnlockScreen(Screen[None]):
    """Screen for unlocking the vault with master password."""

    CSS = """
    UnlockScreen {
        align: center middle;
    }

    #unlock-container {
        width: 60;
        height: auto;
        background: $surface;
        border: thick $primary;
        padding: 2 4;
    }

    #logo {
        text-align: center;
        color: $primary;
        text-style: bold;
        margin-bottom: 1;
    }

    #subtitle {
        text-align: center;
        color: $text-muted;
        margin-bottom: 2;
    }

    #password-input {
        margin-bottom: 1;
    }

    #error-message {
        color: $danger;
        text-align: center;
        height: 1;
        margin-bottom: 1;
    }

    #unlock-button {
        width: 100%;
    }
    """

    def __init__(self, store: VaultStore) -> None:
        """Initialize the unlock screen.

        Args:
            store: VaultStore instance to unlock
        """
        super().__init__()
        self.store = store

    def compose(self) -> ComposeResult:
        """Compose the unlock screen widgets."""
        with Container(id="unlock-container"):
            yield Static("🔐 Term Vault", id="logo")
            yield Static("Enter your master password to unlock", id="subtitle")
            yield Input(
                placeholder="Master password",
                password=True,
                id="password-input",
            )
            yield Label("", id="error-message")
            yield Button("Unlock", variant="primary", id="unlock-button")

    def on_mount(self) -> None:
        """Focus the password input when the screen loads."""
        self.query_one("#password-input", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle unlock button press."""
        if event.button.id == "unlock-button":
            self._attempt_unlock()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle Enter key in password input."""
        if event.input.id == "password-input":
            self._attempt_unlock()

    def _attempt_unlock(self) -> None:
        """Attempt to unlock the vault with the entered password."""
        password_input = self.query_one("#password-input", Input)
        error_label = self.query_one("#error-message", Label)

        password = password_input.value

        if not password:
            error_label.update("Password cannot be empty")
            return

        try:
            # Attempt to unlock the store
            self.store.unlock(password)

            # Success! Dismiss this screen and return to the app
            self.dismiss()

        except InvalidPasswordError:
            # Wrong password or corrupted vault
            error_label.update("❌ Incorrect password or corrupted vault")
            password_input.value = ""
            password_input.focus()

        except Exception as e:
            # Unexpected error
            error_label.update(f"❌ Error: {e}")
            password_input.value = ""
            password_input.focus()
