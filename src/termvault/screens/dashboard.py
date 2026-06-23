"""Main dashboard screen showing vaults and registers."""

from typing import Any

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Footer, Header, Label

from termvault.models import Register, Vault
from termvault.screens.register_form import RegisterFormScreen
from termvault.screens.vault_form import VaultFormScreen
from termvault.store import VaultStore
from termvault.widgets.register_detail import RegisterDetail
from termvault.widgets.register_list import RegisterList
from termvault.widgets.vault_list import VaultList


class DashboardScreen(Screen[Any]):
    """Main dashboard with three-panel layout: vaults | registers | detail."""

    CSS = """
    DashboardScreen {
        layout: vertical;
    }

    #main-container {
        height: 1fr;
        layout: horizontal;
    }

    #vaults-panel {
        width: 1fr;
        border-right: solid $border;
    }

    #registers-panel {
        width: 2fr;
        border-right: solid $border;
    }

    #detail-panel {
        width: 2fr;
    }

    .panel-title {
        background: $surface-alt;
        color: $primary;
        text-style: bold;
        padding: 0 1;
    }

    .panel-content {
        height: 1fr;
    }
    """

    BINDINGS = [
        Binding("n", "new_vault", "New Vault", show=True, priority=True),
        Binding("shift+n", "new_register", "New Register", show=True),
        Binding("e", "edit_selected", "Edit", show=True),
        Binding("d", "delete_selected", "Delete", show=False),
        Binding("ctrl+l", "lock", "Lock", show=True),
        Binding("ctrl+q", "quit", "Quit", show=True),
    ]

    def __init__(self, store: VaultStore) -> None:
        """Initialize the dashboard.

        Args:
            store: VaultStore instance
        """
        super().__init__()
        self.store = store
        self.current_vault: Vault | None = None
        self.current_register: Register | None = None

    def compose(self) -> ComposeResult:
        """Compose the dashboard layout."""
        yield Header(show_clock=True)

        with Horizontal(id="main-container"):
            # Left panel: Vaults
            with Container(id="vaults-panel"):
                yield Label("VAULTS", classes="panel-title")
                with Vertical(classes="panel-content"):
                    yield VaultList(self.store.vaults)

            # Center panel: Registers
            with Container(id="registers-panel"):
                yield Label("REGISTERS", classes="panel-title")
                with Vertical(classes="panel-content"):
                    yield RegisterList([])

            # Right panel: Detail
            with Container(id="detail-panel"):
                yield Label("DETAIL", classes="panel-title")
                with Vertical(classes="panel-content"):
                    yield RegisterDetail(self.store)

        yield Footer()

    def on_mount(self) -> None:
        """Set up the dashboard when mounted."""
        # Select first vault if available
        vault_list = self.query_one(VaultList)
        if self.store.vaults:
            vault_list.select_first()

    def on_vault_list_vault_selected(self, message: VaultList.VaultSelected) -> None:
        """Handle vault selection."""
        self.current_vault = message.vault
        self.current_register = None

        # Update register list
        registers = self.store.get_registers_by_vault(message.vault.id)
        register_list = self.query_one(RegisterList)
        register_list.update_registers(registers)

        # Clear detail panel
        detail = self.query_one(RegisterDetail)
        detail.clear()

        # Select first register if available
        if registers:
            register_list.select_first()

    def on_register_list_register_selected(
        self, message: RegisterList.RegisterSelected
    ) -> None:
        """Handle register selection."""
        self.current_register = message.register

        # Update detail panel
        detail = self.query_one(RegisterDetail)
        detail.show_register(message.register)

    async def action_new_vault(self) -> None:
        """Create a new vault."""
        result: Vault | None = await self.app.push_screen_wait(VaultFormScreen(self.store))

        if result:
            # Refresh vault list
            vault_list = self.query_one(VaultList)
            vault_list.update_vaults(self.store.vaults)

            # Auto-select the new vault
            self.current_vault = result
            registers = self.store.get_registers_by_vault(result.id)
            register_list = self.query_one(RegisterList)
            register_list.update_registers(registers)

            self.notify(f"✓ Created vault '{result.name}'", severity="information")

    async def action_new_register(self) -> None:
        """Create a new register in the current vault."""
        if not self.current_vault:
            self.notify("⚠ Select a vault first", severity="warning")
            return

        result: Register | None = await self.app.push_screen_wait(
            RegisterFormScreen(self.store, self.current_vault.id)
        )

        if result:
            # Refresh register list
            registers = self.store.get_registers_by_vault(self.current_vault.id)
            register_list = self.query_one(RegisterList)
            register_list.update_registers(registers)

            # Auto-select the new register
            self.current_register = result
            detail = self.query_one(RegisterDetail)
            detail.show_register(result)

            self.notify(f"✓ Created register '{result.name}'", severity="information")

    async def action_edit_selected(self) -> None:
        """Edit the currently selected vault or register."""
        if self.current_register:
            # Edit register
            register_result: Register | None = await self.app.push_screen_wait(
                RegisterFormScreen(
                    self.store, self.current_register.vault_id, self.current_register
                )
            )

            if register_result:
                # Refresh displays
                if self.current_vault:
                    registers = self.store.get_registers_by_vault(self.current_vault.id)
                    register_list = self.query_one(RegisterList)
                    register_list.update_registers(registers)

                detail = self.query_one(RegisterDetail)
                detail.show_register(register_result)

                self.notify(f"✓ Updated register '{register_result.name}'", severity="information")

        elif self.current_vault:
            # Edit vault
            vault_result: Vault | None = await self.app.push_screen_wait(
                VaultFormScreen(self.store, self.current_vault)
            )

            if vault_result:
                # Refresh vault list
                vault_list = self.query_one(VaultList)
                vault_list.update_vaults(self.store.vaults)

                self.notify(f"✓ Updated vault '{vault_result.name}'", severity="information")
        else:
            self.notify("⚠ Select a vault or register to edit", severity="warning")

    def action_delete_selected(self) -> None:
        """Delete the currently selected vault or register."""
        # TODO: Implement delete with confirmation dialog
        self.notify("⚠ Delete not yet implemented", severity="warning")

    async def action_lock(self) -> None:
        """Lock the vault and return to unlock screen."""
        self.store.lock()
        from termvault.screens.unlock import UnlockScreen

        def callback(_: Any) -> None:
            # Reload data after unlock
            vault_list = self.query_one(VaultList)
            vault_list.update_vaults(self.store.vaults)
            if self.store.vaults:
                vault_list.select_first()

        await self.app.push_screen(UnlockScreen(self.store), callback)

    async def action_quit(self) -> None:
        """Quit the application."""
        self.app.exit()
