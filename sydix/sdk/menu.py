"""Interactive, session-only provider selection."""
import getpass
import sys

import httpx
import typer

from ..connectors.openai_compat import OpenAICompatConnector
from ..connectors.transport import provider_url
from ..core.wrapper import SYDIX

BANNER = r"""
  SSSS  Y   Y  DDDD   III  X   X
 S       Y Y   D   D   I    X X
  SSS     Y    D   D   I     X
     S    Y    D   D   I    X X
 SSSS     Y    DDDD   III  X   X
"""
# name, base URL (None means local Ollama), suggested model
PROVIDERS = {
    "1": ("Groq", "https://api.groq.com/openai/v1", "openai/gpt-oss-20b"),
    "2": ("Ollama", None, "llama3.2"),
    "3": ("OpenAI", "https://api.openai.com/v1", ""),
    "4": ("Google Gemini", "https://generativelanguage.googleapis.com/v1beta/openai", ""),
    "5": ("OpenRouter", "https://openrouter.ai/api/v1", ""),
    "6": ("NVIDIA NIM", "https://integrate.api.nvidia.com/v1", ""),
    "7": ("Anthropic (compatibility endpoint)", "https://api.anthropic.com/v1", ""),
    "8": ("Custom OpenAI-compatible endpoint", "", ""),
}


def session(choice):
    name, url, default = PROVIDERS[choice]
    if url == "":
        url = provider_url(input("Trusted base URL: ").strip())
    key = ""
    if url is not None:
        typer.echo(f"{name} destination: {url}")
        if not sys.stdin.isatty():
            typer.echo("Open an interactive terminal for hidden key entry.")
            return
        key = getpass.getpass(f"{name} API key (hidden): ").strip()
        if not key and choice != "8":
            typer.echo("No key entered. Returning to menu.")
            return
    model = input(f"Model ID [{default}]: " if default else "Model ID: ").strip() or default
    if not model:
        typer.echo("No model selected.")
        return
    connector = OpenAICompatConnector(model, url, api_key=key) if url else None
    guard = SYDIX(model=model if url else "ollama/" + model, connector=connector,
                  memory=False, max_retries=0)
    typer.echo("Ask a question (3 provider calls per check), or press Enter to return.")
    while question := input("Question: ").strip():
        reply = guard.chat(question)
        typer.echo(reply.answer)
        if reply.correction_reason:
            typer.echo(reply.correction_reason)


def show_menu(start_groq=False):
    typer.echo(BANNER)
    first = "1" if start_groq else None
    while True:
        for number, (name, _, _) in PROVIDERS.items():
            typer.echo(f"  {number}. {name}")
        typer.echo("  0. Exit")
        choice = first or input("Choose a provider: ").strip()
        first = None
        if choice == "0":
            return
        if choice not in PROVIDERS:
            typer.echo("Choose a number from the menu.")
            continue
        try:
            session(choice)
        except httpx.HTTPStatusError as exc:
            typer.echo(f"Provider returned HTTP {exc.response.status_code}. Check key, model and quota.")
        except (httpx.RequestError, RuntimeError, ValueError, KeyError, IndexError):
            typer.echo("Request or configuration failed. Check endpoint, model and network.")
