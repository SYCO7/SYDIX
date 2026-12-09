import typer
from rich.console import Console
from typing import Optional

from .python_sdk import SYDIX

app = typer.Typer(help="Run SYDIX middleware from the terminal.")
console = Console()


@app.callback()
def main():
    """Inspect model answers with the configured detectors."""


@app.command()
def run(
    model: Optional[str] = typer.Option(None, "--model"),
    memory: Optional[str] = typer.Option(None, "--memory"),
    config: Optional[str] = typer.Option(None, "--config"),
):
    if memory is not None and memory.lower() not in {"on", "off"}:
        raise typer.BadParameter("Use on or off", param_hint="--memory")
    guard = SYDIX(
        model=model,
        memory=None if memory is None else memory.lower() == "on",
        config_path=config,
    )
    prompt = console.input("[bold cyan]Prompt:[/bold cyan] ")
    response = guard.chat(prompt)
    console.print(response.answer, markup=False, highlight=False)
    console.print(f"Corrected: {response.was_corrected}")
    if response.correction_reason:
        console.print(response.correction_reason, markup=False, highlight=False)


if __name__ == "__main__":
    app()
