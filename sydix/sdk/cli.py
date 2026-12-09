"""Command-line entrypoints for SYDIX."""
from importlib.metadata import PackageNotFoundError, version as package_version
import time
from typing import Optional

from rich.console import Console, Group
from rich.panel import Panel
from rich.rule import Rule
from rich.text import Text
import typer

from .brand import panel_box, show_brand, supports_unicode
from .menu import show_menu
from .python_sdk import SYDIX

app = typer.Typer(help="Run SYDIX middleware from the terminal.")
console = Console(highlight=False)


def _version_callback(value: bool) -> None:
    if value:
        try:
            ver = package_version("sydix")
        except PackageNotFoundError:
            ver = "0.1.0"
        typer.echo(f"SYDIX {ver}")
        raise typer.Exit()


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    groq: bool = typer.Option(False, "--groq", help="Open the Groq menu directly."),
    version: bool = typer.Option(
        False,
        "--version",
        "-V",
        callback=_version_callback,
        is_eager=True,
        help="Show the SYDIX version and exit.",
    ),
):
    """Inspect model answers with the configured detectors."""
    if ctx.invoked_subcommand is None:
        show_menu(start_groq=groq)


@app.command()
def credits():
    """Display the SYDIX logo and developer GitHub links."""
    show_brand(console)


@app.command()
def run(
    model: Optional[str] = typer.Option(None, "--model"),
    memory: Optional[str] = typer.Option(None, "--memory"),
    config: Optional[str] = typer.Option(None, "--config"),
    context: str = typer.Option("", "--context", "-c", help="Reference context for RAG-grounded answers."),
):
    """Run a single consistency-checked prompt from the terminal."""
    if memory is not None and memory.lower() not in {"on", "off"}:
        raise typer.BadParameter("Use on or off", param_hint="--memory")
    guard = SYDIX(
        model=model,
        memory=None if memory is None else memory.lower() == "on",
        config_path=config,
    )
    try:
        prompt = console.input("[bold #5eead4]Prompt:[/bold #5eead4] ")
    except (EOFError, KeyboardInterrupt):
        return

    started = time.perf_counter()
    if console.is_terminal:
        with console.status(
            f"[bold #5eead4]Checking consistency ({guard.model})...[/bold #5eead4]",
            spinner="dots",
        ) as status:
            def _update_status(message: str) -> None:
                status.update(f"[bold #5eead4]{message}[/bold #5eead4]")

            if context:
                response = guard.chat(prompt, context=context, on_status=_update_status)
            else:
                response = guard.chat(prompt, on_status=_update_status)
    elif context:
        response = guard.chat(prompt, context=context)
    else:
        response = guard.chat(prompt)
    elapsed = time.perf_counter() - started

    unicode_mode = supports_unicode(console)
    icon = ("!" if response.was_corrected else ("✓" if unicode_mode else "[OK]"))
    status_style = "yellow" if response.was_corrected else "green"
    title = (
        f"[bold {status_style}]{icon} "
        f"{'Flagged / Corrected' if response.was_corrected else 'Verified Consistent'}"
        f"[/bold {status_style}]"
    )

    body: list[object] = [Text(response.answer, style="bright_white")]
    if response.correction_reason:
        body.append(Rule(style="dim #334155"))
        note = Text()
        note.append("Reason: ", style="bold yellow")
        note.append(response.correction_reason, style="yellow")
        body.append(note)

    console.print(
        Panel(
            Group(*body),
            title=title,
            subtitle=f"[dim]{guard.model} ({elapsed:.2f}s)[/dim]",
            box=panel_box(console),
            border_style=status_style,
            padding=(0, 2),
        )
    )
    console.print(f"Corrected: {response.was_corrected}")


if __name__ == "__main__":
    app()
