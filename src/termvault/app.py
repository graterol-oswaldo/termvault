"""Main Textual application for Term Vault."""

from pathlib import Path
from typing import Any

from textual.app import App

from termvault.screens.dashboard import DashboardScreen
from termvault.screens.unlock import UnlockScreen
from termvault.store import VaultStore


class TermVaultApp(App[None]):
    """Term Vault - A beautiful terminal vault for secrets and passwords."""

    CSS_PATH = "styles/app.tcss"

    # Define CSS variables inline to ensure they're available to all screens
    CSS = """
    /* CSS Variables */
    * {
        $primary: #7C3AED;
        $secondary: #06B6D4;
        $success: #22C55E;
        $warning: #F59E0B;
        $danger: #EF4444;
        $surface: #1E1E2E;
        $surface-alt: #2A2A3E;
        $border: #3B3B52;
        $text: #CDD6F4;
        $text-muted: #6C7086;
        $secret-mask: #F59E0B;
    }
    """

    TITLE = "Term Vault"

    def __init__(self, vault_path: Path | None = None) -> None:
        """Initialize the Term Vault app.

        Args:
            vault_path: Optional custom path to vault file
        """
        super().__init__()
        self.store = VaultStore(vault_path=vault_path)

    def on_mount(self) -> None:
        """Set up the app when it mounts."""
        # Start by showing the unlock screen
        def callback(_: Any) -> None:
            self._on_unlocked()

        self.push_screen(UnlockScreen(self.store), callback)

    def _on_unlocked(self) -> None:
        """Called when the unlock screen is dismissed (vault unlocked)."""
        # Switch to the dashboard
        self.push_screen(DashboardScreen(self.store))

    async def action_quit(self) -> None:
        """Quit the application."""
        # Lock the vault before exiting
        if not self.store.is_locked():
            self.store.lock()
        self.exit()
