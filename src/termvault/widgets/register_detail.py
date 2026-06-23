"""Register detail panel showing register information with value masking.

SECURITY CRITICAL: This widget handles display of secret values.
- Values are ALWAYS masked by default (🔒 ••••••••)
- Revealed values shown in danger color with warning prefix
- Never log or print the decrypted value
"""

from textual.app import ComposeResult
from textual.containers import Container, Vertical
from textual.widget import Widget
from textual.widgets import Button, Static

from termvault.models import Register
from termvault.store import VaultStore


class RegisterDetail(Widget):
    """Widget displaying detailed information about a register.

    Security requirements:
    - Value is masked by default (🔒 ••••••••)
    - Reveal toggle shows value in danger color with ⚠ prefix
    - Value resets to masked when different register is selected
    """

    DEFAULT_CSS = """
    RegisterDetail {
        width: 100%;
        height: 100%;
        padding: 1 2;
    }

    RegisterDetail .field-label {
        color: $text-muted;
        text-style: bold;
        margin-top: 1;
    }

    RegisterDetail .field-value {
        color: $text;
        margin-bottom: 1;
    }

    RegisterDetail .value-masked {
        color: $secret-mask;
        text-style: bold;
    }

    RegisterDetail .value-revealed {
        color: $danger;
        text-style: bold;
    }

    RegisterDetail .tag-pill {
        color: $secondary;
        text-style: bold;
    }

    RegisterDetail .action-buttons {
        margin-top: 2;
    }

    RegisterDetail Button {
        margin-right: 1;
    }

    RegisterDetail .empty-state {
        text-align: center;
        color: $text-muted;
        padding: 4 2;
    }
    """

    def __init__(self, store: VaultStore) -> None:
        """Initialize the register detail panel.

        Args:
            store: VaultStore instance for decrypting values
        """
        super().__init__()
        self.store = store
        self.current_register: Register | None = None
        self.value_revealed = False

    def compose(self) -> ComposeResult:
        """Compose the detail panel."""
        yield Static("Select a register to view details", classes="empty-state", id="empty-message")
        yield Container(id="detail-container")

    def show_register(self, register: Register) -> None:
        """Display a register's details.

        Args:
            register: Register to display
        """
        self.current_register = register
        self.value_revealed = False  # Reset reveal state

        # Hide empty state
        self.query_one("#empty-message", Static).display = False

        # Clear and rebuild detail container
        container = self.query_one("#detail-container", Container)
        container.remove_children()

        with container:
            # Name
            self.mount(Static("Name", classes="field-label"))
            self.mount(Static(register.name, classes="field-value"))

            # Description
            if register.description:
                self.mount(Static("Description", classes="field-label"))
                self.mount(Static(register.description, classes="field-value"))

            # Tags
            if register.tags:
                self.mount(Static("Tags", classes="field-label"))
                tags_str = " ".join(f"#{tag}" for tag in register.tags)
                self.mount(Static(tags_str, classes="field-value tag-pill"))

            # Value (masked by default)
            self.mount(Static("Value", classes="field-label"))
            self.mount(Static("🔒 ••••••••", classes="field-value value-masked", id="value-display"))

            # Action buttons
            with Vertical(classes="action-buttons"):
                self.mount(Button("👁 Reveal", id="reveal-button", variant="default"))
                self.mount(Button("📋 Copy", id="copy-button", variant="primary"))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "reveal-button":
            self._toggle_value_reveal()
        elif event.button.id == "copy-button":
            self._copy_value()

    def _toggle_value_reveal(self) -> None:
        """Toggle between showing and hiding the secret value.

        SECURITY: Only reveals value in this panel. Never logs it.
        """
        if not self.current_register:
            return

        self.value_revealed = not self.value_revealed
        value_display = self.query_one("#value-display", Static)
        reveal_button = self.query_one("#reveal-button", Button)

        if self.value_revealed:
            # Reveal the value
            try:
                decrypted_value = self.store.get_register_value(self.current_register.id)
                # Show in danger color with warning prefix
                value_display.update(f"⚠  {decrypted_value}")
                value_display.remove_class("value-masked")
                value_display.add_class("value-revealed")
                reveal_button.label = "🙈 Hide"
            except Exception as e:
                value_display.update(f"❌ Error: {e}")
        else:
            # Hide the value
            value_display.update("🔒 ••••••••")
            value_display.remove_class("value-revealed")
            value_display.add_class("value-masked")
            reveal_button.label = "👁 Reveal"

    def _copy_value(self) -> None:
        """Copy the register's value to clipboard.

        SECURITY: Never displays the value on screen during this operation.
        """
        if not self.current_register:
            return

        try:
            # Decrypt the value
            decrypted_value = self.store.get_register_value(self.current_register.id)

            # Copy to clipboard without displaying
            import pyperclip

            pyperclip.copy(decrypted_value)

            # Show non-revealing confirmation
            self.app.notify(
                f"✓ {self.current_register.name} copied to clipboard",
                severity="information",
                timeout=3,
            )

            # Schedule clipboard clear after 30 seconds
            self.set_timer(30, self._clear_clipboard)

        except Exception as e:
            self.app.notify(f"❌ Failed to copy: {e}", severity="error")

    def _clear_clipboard(self) -> None:
        """Clear the clipboard after 30 seconds.

        SECURITY: Prevents secrets from persisting in clipboard.
        """
        try:
            import pyperclip

            pyperclip.copy("")  # Clear clipboard
            self.app.notify("🔒 Clipboard cleared", severity="information", timeout=2)
        except Exception:
            # Silently fail if clipboard unavailable
            pass

    def clear(self) -> None:
        """Clear the detail panel."""
        self.current_register = None
        self.value_revealed = False
        self.query_one("#empty-message", Static).display = True
        self.query_one("#detail-container", Container).remove_children()
