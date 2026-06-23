"""Register list widget showing registers for a vault."""

from textual.app import ComposeResult
from textual.message import Message
from textual.widget import Widget
from textual.widgets import ListItem, ListView, Static

from termvault.models import Register


class RegisterList(Widget):
    """Widget displaying a scrollable list of registers."""

    DEFAULT_CSS = """
    RegisterList {
        width: 100%;
        height: 100%;
    }

    RegisterList .register-item {
        padding: 0 1;
    }

    RegisterList .register-item:hover {
        background: $surface-alt;
    }

    RegisterList ListView > ListItem.--highlight {
        background: $primary 30%;
    }

    RegisterList .register-name {
        text-style: bold;
        color: $text;
    }

    RegisterList .register-tags {
        color: $secondary;
    }

    RegisterList .register-desc {
        color: $text-muted;
        text-style: italic;
    }

    RegisterList .empty-state {
        text-align: center;
        color: $text-muted;
        padding: 2;
    }
    """

    class RegisterSelected(Message):
        """Message sent when a register is selected."""

        def __init__(self, register: Register) -> None:
            self.register = register
            super().__init__()

    def __init__(self, registers: list[Register]) -> None:
        """Initialize the register list.

        Args:
            registers: List of registers to display
        """
        super().__init__()
        self.registers = registers

    def compose(self) -> ComposeResult:
        """Compose the register list."""
        if not self.registers:
            yield Static("Press 'n' to create your first register", classes="empty-state")
        else:
            with ListView():
                for register in self.registers:
                    # Format: name + tags + description
                    tags_str = " ".join(f"#{tag}" for tag in register.tags) if register.tags else ""
                    desc_str = f" — {register.description}" if register.description else ""

                    display = f"🔑 {register.name}"
                    if tags_str:
                        display += f" [dim]{tags_str}[/dim]"
                    if desc_str:
                        display += desc_str

                    yield ListItem(
                        Static(display, classes="register-item", markup=True),
                        id=f"register-{register.id}",
                    )

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle register selection."""
        # Extract register ID from ListItem ID
        if event.item.id and event.item.id.startswith("register-"):
            register_id = event.item.id[9:]  # Remove "register-" prefix
            for register in self.registers:
                if register.id == register_id:
                    self.post_message(self.RegisterSelected(register))
                    break

    def update_registers(self, registers: list[Register]) -> None:
        """Update the list of registers.

        Args:
            registers: New list of registers
        """
        self.registers = registers
        # Remove all children and recreate
        self.remove_children()
        for child in self.compose():
            self.mount(child)

    def select_first(self) -> None:
        """Select the first register in the list."""
        if self.registers:
            list_view = self.query_one(ListView)
            list_view.index = 0
