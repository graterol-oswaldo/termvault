"""CLI entry point for Term Vault.

Provides the `termv` command with subcommands for:
- Launching the TUI (default)
- Headless operations (copy, list-vaults, list-registers)
- Version info
"""

import sys
from pathlib import Path

import typer
from rich.console import Console

from termvault import __version__

app = typer.Typer(
    name="termv",
    help="A beautiful terminal vault for secrets, passwords, and tokens",
    add_completion=False,
    invoke_without_command=True,
)

console = Console()


@app.callback()
def callback(
    ctx: typer.Context,
    version_flag: bool = typer.Option(
        None, "--version", "-v", help="Show version and exit", is_eager=True
    ),
) -> None:
    """Term Vault - A beautiful terminal vault for secrets and passwords.
    
    Run without arguments to launch the TUI.
    """
    if version_flag:
        console.print(f"[bold cyan]Term Vault[/bold cyan] version {__version__}")
        raise typer.Exit()
    
    # If no subcommand was invoked, launch the TUI
    if ctx.invoked_subcommand is None:
        from termvault.app import TermVaultApp

        app_instance = TermVaultApp()
        app_instance.run()


@app.command()
def version() -> None:
    """Print version information."""
    console.print(f"[bold cyan]Term Vault[/bold cyan] version {__version__}")


@app.command(name="list-vaults")
def list_vaults() -> None:
    """List all vault names (headless mode).

    Requires master password. No secrets are displayed.
    """
    console.print("[yellow]Headless list-vaults not yet implemented[/yellow]")
    console.print("Use [cyan]termv[/cyan] to launch the full TUI")


@app.command(name="list-registers")
def list_registers(vault: str = typer.Argument(..., help="Vault name")) -> None:
    """List all register names in a vault (headless mode).

    Requires master password. No secret values are displayed.
    """
    console.print(f"[yellow]Headless list-registers for '{vault}' not yet implemented[/yellow]")
    console.print("Use [cyan]termv[/cyan] to launch the full TUI")


@app.command()
def copy(
    vault: str = typer.Argument(..., help="Vault name"),
    register: str = typer.Argument(..., help="Register name"),
) -> None:
    """Copy a register's value to clipboard (headless mode).

    Prompts for master password interactively. The value is never displayed.
    """
    console.print(
        f"[yellow]Headless copy for '{vault}/{register}' not yet implemented[/yellow]"
    )
    console.print("Use [cyan]termv[/cyan] to launch the full TUI")


@app.command(name="open")
def open_vault(vault: str = typer.Argument(..., help="Vault name to open")) -> None:
    """Launch TUI with a specific vault pre-selected."""
    console.print(f"[cyan]Opening vault '{vault}'...[/cyan]")
    from termvault.app import TermVaultApp

    app_instance = TermVaultApp()
    app_instance.run()


if __name__ == "__main__":
    app()
