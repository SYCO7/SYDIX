import typer
from rich.console import Console

from .python_sdk import HalluGuard

app = typer.Typer(help="Run HalluGuard middleware from the terminal.")
console = Console()


@app.command()
def run(
    model: str = typer.Option("ollama/llama3.2", "--model"),
    memory: str = typer.Option("on", "--memory"),
):
    detector_names = ["nli", "self_consistency"]
    guard = HalluGuard(
        model=model,
        detectors=detector_names,
        max_retries=3,
        memory=memory.lower() == "on",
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
