import typer
from rich.console import Console
from typing import Optional

from .python_sdk import SYDIX

app = typer.Typer(help="Run SYDIX middleware from the terminal.")
console = Console()


@app.command()
def run(
    model: Optional[str] = typer.Option(None, "--model"),
    memory: Optional[str] = typer.Option(None, "--memory"),
    config: Optional[str] = typer.Option(None, "--config"),
):
    detector_names = ["nli", "self_consistency"]
    guard = SYDIX(
        model=model,
        detectors=detector_names,
        max_retries=3,
        memory=None if memory is None else memory.lower() == "on",
        config_path=config,
    )
    prompt = console.input("[bold cyan]Prompt:[/bold cyan] ")
    response = guard.chat(prompt)
    console.print(response.answer)
    console.print(
        f"[yellow]Corrected: {response.was_corrected}[/yellow]"
        + (
            f"\n[red]{response.correction_reason}[/red]"
            if response.correction_reason
            else ""
        )
    )


if __name__ == "__main__":
    app()
