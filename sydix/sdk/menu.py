"""Interactive, session-only provider selection and terminal UX."""
from dataclasses import dataclass
import os
import sys
import time
from typing import Optional

import httpx
from rich.console import Console, Group
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text
import typer

from ..connectors.openai_compat import OpenAICompatConnector
from ..connectors.transport import provider_url
from ..core.wrapper import SYDIX

from .brand import (
    COLORS,
    build_credits_table,
    panel_box,
    show_brand,
    show_goodbye,
    supports_unicode,
)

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

PROVIDER_META = {
    "1": {"mode": "Hosted", "endpoint": "api.groq.com", "env": "GROQ_API_KEY", "auth": "API Key"},
    "2": {"mode": "Local", "endpoint": "localhost:11434", "env": None, "auth": "No Key"},
    "3": {"mode": "Hosted", "endpoint": "api.openai.com", "env": "OPENAI_API_KEY", "auth": "API Key"},
    "4": {"mode": "Hosted", "endpoint": "generativelanguage.googleapis.com", "env": "GEMINI_API_KEY", "auth": "API Key"},
    "5": {"mode": "Hosted", "endpoint": "openrouter.ai", "env": "OPENROUTER_API_KEY", "auth": "API Key"},
    "6": {"mode": "Hosted", "endpoint": "integrate.api.nvidia.com", "env": "NVIDIA_API_KEY", "auth": "API Key"},
    "7": {"mode": "Hosted", "endpoint": "api.anthropic.com (compat)", "env": "ANTHROPIC_API_KEY", "auth": "API Key"},
    "8": {"mode": "Custom", "endpoint": "User-supplied URL", "env": "SYDIX_API_KEY", "auth": "Optional"},
}

PROVIDER_ALIASES = {
    "groq": "1",
    "ollama": "2",
    "local": "2",
    "openai": "3",
    "gemini": "4",
    "google": "4",
    "openrouter": "5",
    "nvidia": "6",
    "nim": "6",
    "anthropic": "7",
    "claude": "7",
    "custom": "8",
}


@dataclass
class SessionSettings:
    """Mutable session-only settings for consistency checks."""

    max_retries: int = 0
    memory: bool = False
    consistency_mode: str = "auto"


def _new_stats() -> dict[str, float | int]:
    return {"asked": 0, "verified": 0, "flagged": 0, "total_latency": 0.0}


def _safe_input(prompt: str) -> Optional[str]:
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        return None


def _print_notice(console: Console, message: str, style: str = "yellow", title: Optional[str] = None) -> None:
    text = Text(message, style=style)
    if title:
        console.print(Panel(text, title=title, box=panel_box(console), border_style=style, padding=(0, 2)))
    else:
        console.print(text)


def _render_provider_menu(console: Console, settings: SessionSettings) -> None:
    unicode_mode = supports_unicode(console)
    table = Table(
        box=None,
        expand=True,
        show_header=True,
        header_style="bold #93c5fd",
        pad_edge=False,
        padding=(0, 1),
    )
    table.add_column("Provider", style="bold bright_white", no_wrap=False, min_width=32)
    table.add_column("Mode", no_wrap=True, min_width=6)
    table.add_column("Default Model", style="cyan", no_wrap=True, min_width=18)
    table.add_column("Auth", no_wrap=True, min_width=8)

    for number, (name, _, default) in PROVIDERS.items():
        meta = PROVIDER_META[number]
        mode = meta["mode"]
        mode_style = "bold green" if mode == "Local" else ("bold #f0abfc" if mode == "Custom" else "#67e8f9")
        auth_style = "green" if meta["auth"] == "No Key" else "dim bright_white"
        provider_label = Text()
        provider_label.append(f"{number}. {name}", style="bold bright_white")
        model_label = Text(default if default else "model ID", style="cyan" if default else "dim")
        table.add_row(
            provider_label,
            Text(mode, style=mode_style),
            model_label,
            Text(meta["auth"], style=auth_style),
        )

    dot = " · " if unicode_mode else " | "
    actions = Text()
    actions.append("Actions: ", style="bold #c4b5fd")
    actions.append("[s]", style="bold #5eead4")
    actions.append(" Settings", style="bright_white")
    actions.append(dot, style="dim")
    actions.append("[h]", style="bold #5eead4")
    actions.append(" Help", style="bright_white")
    actions.append(dot, style="dim")
    actions.append("[a]", style="bold #5eead4")
    actions.append(" Contributors & About", style="bright_white")
    actions.append(dot, style="dim")
    actions.append("[0]", style="bold #f0abfc")
    actions.append(" Exit", style="bright_white")

    status_line = Text()
    status_line.append("Session defaults: ", style="dim")
    status_line.append(f"retries={settings.max_retries}", style="#67e8f9")
    status_line.append(dot, style="dim")
    status_line.append(f"memory={'on' if settings.memory else 'off'}", style="#67e8f9")
    status_line.append(dot, style="dim")
    status_line.append(f"mode={settings.consistency_mode}", style="#67e8f9")
    status_line.append(dot, style="dim")
    status_line.append("3 checks/question", style="dim")

    console.print(
        Panel(
            Group(table, Rule(style="dim #334155"), actions, status_line),
            title="[bold #5eead4]Provider Hub[/bold #5eead4]",
            subtitle="[dim]Select 1-8 or type provider name[/dim]",
            box=panel_box(console),
            border_style="#334155",
            padding=(0, 2),
        )
    )


def _show_help(console: Console) -> None:
    unicode_mode = supports_unicode(console)
    bullet = "•" if unicode_mode else "*"
    guide = Text()
    guide.append(f"{bullet} How SYDIX checks answers\n", style="bold #5eead4")
    guide.append(
        "  Each question runs up to 3 consistency calls against your chosen model. "
        "If answers disagree, SYDIX flags or withholds the response.\n\n",
        style="bright_white",
    )
    guide.append(f"{bullet} Security & Privacy\n", style="bold #67e8f9")
    guide.append(
        "  API keys stay in memory for the current session only and are never saved to disk. "
        "Remote custom endpoints must use HTTPS.\n\n",
        style="bright_white",
    )
    guide.append(f"{bullet} Troubleshooting\n", style="bold #c4b5fd")

    tips = Table(box=None, show_header=False, pad_edge=False, padding=(0, 2))
    tips.add_column(style="bold yellow", no_wrap=True)
    tips.add_column(style="bright_white")
    tips.add_row("401 / 403", "Verify the API key belongs to the selected provider and has access.")
    tips.add_row("404", "Check the exact model ID in your provider's model catalog.")
    tips.add_row("429", "Provider rate limit or quota reached; wait or switch models.")
    tips.add_row("Ollama error", "Ensure Ollama is running ('ollama serve') and the model is pulled.")

    console.print()
    console.print(
        Panel(
            Group(guide, tips),
            title="[bold #67e8f9]Quick Guide & Troubleshooting[/bold #67e8f9]",
            box=panel_box(console),
            border_style="#67e8f9",
            padding=(1, 2),
        )
    )
    console.print()


def _show_about(console: Console) -> None:
    unicode_mode = supports_unicode(console)
    about = Text()
    about.append("SYDIX ", style="bold #5eead4")
    about.append("is an LLM hallucination detection & model consistency middleware.\n", style="bright_white")
    about.append("Pipeline: ", style="bold #93c5fd")
    about.append("Connector -> Self-Consistency / NLI / Confidence Detectors -> Interceptor -> Safe Fallback\n", style="dim bright_white")
    about.append("Note: ", style="bold yellow")
    about.append("Consistency indicates agreement across samples, not guaranteed factual truth.", style="bright_white")

    console.print()
    console.print(
        Panel(
            Group(
                about,
                Rule(style="dim #334155"),
                Text("Developers & Contributors", style="bold #c4b5fd"),
                build_credits_table(unicode_mode=unicode_mode),
            ),
            title="[bold #c4b5fd]About SYDIX[/bold #c4b5fd]",
            box=panel_box(console),
            border_style="#c4b5fd",
            padding=(1, 2),
        )
    )
    console.print()


def _configure_settings(console: Console, settings: SessionSettings) -> None:
    info = Text()
    info.append("Current session settings:\n", style="bold #5eead4")
    info.append(f"  1. Max self-correction retries : {settings.max_retries} (0 = withhold immediately, 1-3 = revise)\n")
    info.append(f"  2. Local flagged-pattern memory: {'on' if settings.memory else 'off'} (off keeps zero local history)\n")
    info.append(f"  3. Consistency matching mode   : {settings.consistency_mode} (auto / exact / similarity)")
    console.print()
    console.print(
        Panel(
            info,
            title="[bold #5eead4]Session Settings[/bold #5eead4]",
            box=panel_box(console),
            border_style="#5eead4",
            padding=(0, 2),
        )
    )

    raw_retries = _safe_input(f"Max retries (0-3) [{settings.max_retries}]: ")
    if raw_retries is None:
        return
    raw_retries = raw_retries.strip()
    if raw_retries:
        if raw_retries.isdigit() and 0 <= int(raw_retries) <= 3:
            settings.max_retries = int(raw_retries)
        else:
            _print_notice(console, "Keeping existing retry count (enter 0-3).", style="yellow")

    current_mem = "on" if settings.memory else "off"
    raw_mem = _safe_input(f"Local memory (on/off) [{current_mem}]: ")
    if raw_mem is None:
        return
    raw_mem = raw_mem.strip().lower()
    if raw_mem in {"on", "true", "yes", "y"}:
        settings.memory = True
    elif raw_mem in {"off", "false", "no", "n"}:
        settings.memory = False
    elif raw_mem:
        _print_notice(console, "Keeping existing memory setting (enter on or off).", style="yellow")

    raw_mode = _safe_input(f"Consistency mode (auto/exact/similarity) [{settings.consistency_mode}]: ")
    if raw_mode is None:
        return
    raw_mode = raw_mode.strip().lower()
    if raw_mode in {"auto", "exact", "similarity"}:
        settings.consistency_mode = raw_mode
    elif raw_mode:
        _print_notice(console, "Keeping existing mode (enter auto, exact, or similarity).", style="yellow")
    console.print()


def _render_session_header(
    console: Console,
    name: str,
    url: Optional[str],
    model: str,
    settings: SessionSettings,
    has_context: bool = False,
) -> None:
    unicode_mode = supports_unicode(console)
    dot = " · " if unicode_mode else " | "
    calls = 3 * (settings.max_retries + 1)

    summary = Text()
    summary.append("Provider: ", style="dim")
    summary.append(name, style="bold bright_white")
    summary.append(dot, style="dim")
    summary.append("Model: ", style="dim")
    summary.append(model, style="bold #5eead4")
    summary.append("\n")
    summary.append("Endpoint: ", style="dim")
    summary.append(url if url else "Local Ollama (http://localhost:11434)", style="#93c5fd")
    summary.append(dot, style="dim")
    summary.append("Checks: ", style="dim")
    summary.append(
        f"3 calls/check ({settings.consistency_mode})"
        if settings.max_retries == 0
        else f"up to {calls} calls ({settings.max_retries} retries, {settings.consistency_mode})",
        style="#67e8f9",
    )
    if has_context:
        summary.append(dot, style="dim")
        summary.append("RAG context: active", style="bold green")

    commands = Text()
    commands.append("Commands: ", style="bold #c4b5fd")
    for idx, cmd in enumerate(("/help", "/stats", "/model", "/context", "/settings", "/clear", "/back", "/exit")):
        if idx:
            commands.append("  ", style="dim")
        commands.append(cmd, style="bold #5eead4")
    commands.append("  (or Enter to return)", style="dim")

    console.print()
    console.print(
        Panel(
            Group(summary, Rule(style="dim #334155"), commands),
            title="[bold #5eead4]Active SYDIX Session[/bold #5eead4]",
            box=panel_box(console),
            border_style="#5eead4",
            padding=(0, 2),
        )
    )


def _render_reply(console: Console, reply: object, model: str, elapsed: float) -> None:
    unicode_mode = supports_unicode(console)
    answer_text = str(getattr(reply, "answer", ""))
    reason = str(getattr(reply, "correction_reason", "") or "")
    flagged = bool(getattr(reply, "was_corrected", False) or reason)

    if not flagged:
        icon = "✓" if unicode_mode else "[OK]"
        status_title = f"[bold green]{icon} Verified Consistent[/bold green]"
        border = "green"
    elif "reliably verify" in answer_text.lower():
        icon = "!"
        status_title = f"[bold red]{icon} Response Withheld[/bold red]"
        border = "red"
    else:
        icon = "↻" if unicode_mode else "[!]"
        status_title = f"[bold yellow]{icon} Consistency Alert[/bold yellow]"
        border = "yellow"

    subtitle = Text()
    subtitle.append(model, style="dim")
    subtitle.append(f"  ({elapsed:.2f}s)", style="dim #67e8f9")

    content: list[object] = [Text(answer_text, style="bright_white")]
    if reason:
        content.append(Rule(style="dim #334155"))
        reason_line = Text()
        reason_line.append("Check note: ", style="bold yellow")
        reason_line.append(reason, style="yellow")
        content.append(reason_line)

    console.print()
    console.print(
        Panel(
            Group(*content),
            title=status_title,
            subtitle=subtitle,
            box=panel_box(console),
            border_style=border,
            padding=(0, 2),
        )
    )
    console.print()


def _render_session_help(console: Console) -> None:
    cmds = Table(box=None, show_header=False, pad_edge=False, padding=(0, 2))
    cmds.add_column(style="bold #5eead4", no_wrap=True)
    cmds.add_column(style="bright_white")
    cmds.add_row("/help", "Show available session commands")
    cmds.add_row("/stats", "Show questions checked, verified, flagged, and average latency")
    cmds.add_row("/model", "Switch the active model ID without re-entering your API key")
    cmds.add_row("/context", "Set or clear RAG reference context for grounded answers")
    cmds.add_row("/settings", "Adjust retries (0-3), memory (on/off), and consistency mode")
    cmds.add_row("/clear", "Clear the terminal and redraw the SYDIX header")
    cmds.add_row("/back", "Return to the provider selection menu (or press Enter)")
    cmds.add_row("/exit", "Exit SYDIX and view session summary")
    console.print(Panel(cmds, title="[bold #67e8f9]Session Commands[/bold #67e8f9]", box=panel_box(console), border_style="#67e8f9", padding=(0, 2)))


def _render_stats(console: Console, stats: dict[str, float | int]) -> None:
    asked = int(stats["asked"])
    verified = int(stats["verified"])
    flagged = int(stats["flagged"])
    avg = (float(stats["total_latency"]) / asked) if asked else 0.0
    line = Text()
    line.append(f"Questions: {asked}", style="bold bright_white")
    line.append("  |  ", style="dim")
    line.append(f"Verified: {verified}", style="bold green")
    line.append("  |  ", style="dim")
    line.append(f"Flagged/Withheld: {flagged}", style="bold yellow" if flagged else "dim")
    line.append("  |  ", style="dim")
    line.append(f"Avg latency: {avg:.2f}s", style="#67e8f9")
    console.print(Panel(line, title="[bold #93c5fd]Session Stats[/bold #93c5fd]", box=panel_box(console), border_style="#93c5fd", padding=(0, 2)))


def _build_guard(model: str, url: Optional[str], key: str, settings: SessionSettings) -> SYDIX:
    connector = OpenAICompatConnector(model, url, api_key=key) if url else None
    guard = SYDIX(
        model=model if url else "ollama/" + model,
        connector=connector,
        memory=settings.memory,
        max_retries=settings.max_retries,
    )
    if settings.consistency_mode != "auto":
        for detector in getattr(guard, "detectors", ()):
            if hasattr(detector, "mode"):
                detector.mode = settings.consistency_mode
    return guard


def _format_provider_error(exc: Exception, name: str, url: Optional[str]) -> tuple[str, str]:
    if isinstance(exc, httpx.HTTPStatusError):
        code = exc.response.status_code
        if code in (401, 403):
            return (
                f"Provider returned HTTP {code} (Unauthorized).",
                f"Check that your {name} API key is valid and has access to this model.",
            )
        if code == 404:
            return (
                "Provider returned HTTP 404 (Not Found).",
                f"Verify the exact model ID and base URL for {name}.",
            )
        if code == 429:
            return (
                "Provider returned HTTP 429 (Rate Limit / Quota).",
                "Wait a moment or check your plan quota (SYDIX runs multiple checks per question).",
            )
        return (
            f"Provider returned HTTP {code}.",
            "Check your API key, model ID, and account quota.",
        )
    if isinstance(exc, httpx.ConnectError):
        if url is None:
            return (
                "Could not connect to local Ollama (http://localhost:11434).",
                "Start Ollama ('ollama serve') and make sure your model is pulled ('ollama pull <model>').",
            )
        return (
            f"Could not connect to {name}.",
            "Check your internet connection, firewall, or endpoint URL.",
        )
    if isinstance(exc, ValueError):
        return ("Invalid endpoint or configuration.", str(exc))
    return (
        "Request or configuration failed.",
        "Check endpoint, model ID, and network connectivity.",
    )


def session(
    choice: str,
    settings: Optional[SessionSettings] = None,
    stats: Optional[dict[str, float | int]] = None,
    console: Optional[Console] = None,
) -> str:
    """Run an interactive Q&A session for the selected provider."""
    console = console or Console(highlight=False)
    settings = settings or SessionSettings()
    stats = stats if stats is not None else _new_stats()

    name, url, default = PROVIDERS[choice]
    meta = PROVIDER_META.get(choice, {})
    if url == "":
        raw_url = _safe_input("Trusted base URL: ")
        if raw_url is None:
            return "back"
        url = provider_url(raw_url.strip())

    key = ""
    if url is not None:
        typer.echo(f"{name} destination: {url}")
        if not sys.stdin.isatty():
            typer.echo("Open an interactive terminal for key entry.")
            return "back"
        env_name = meta.get("env")
        env_key = os.getenv(env_name, "").strip() if env_name else ""
        if env_key:
            console.print(
                Text(
                    f"Tip: Found {env_name} in environment — press Enter to reuse it, or paste a new key.",
                    style="dim #67e8f9",
                )
            )
        raw_key = _safe_input(f"{name} API key (visible on screen): ")
        if raw_key is None:
            return "back"
        key = raw_key.strip() or env_key
        if not key and choice != "8":
            _print_notice(console, "No key entered. Returning to menu.", style="yellow")
            return "back"

    raw_model = _safe_input(f"Model ID [{default}]: " if default else "Model ID: ")
    if raw_model is None:
        return "back"
    model = raw_model.strip() or default
    if not model:
        _print_notice(console, "No model selected.", style="yellow")
        return "back"

    guard = _build_guard(model, url, key, settings)
    context_text = ""
    _render_session_header(console, name, url, model, settings, has_context=False)

    while True:
        raw_question = _safe_input("Question: ")
        if raw_question is None:
            return "back"
        question = raw_question.strip()
        if not question:
            return "back"

        command = question.lower()
        if command in {"/back", "/menu"}:
            return "back"
        if command in {"/exit", "/quit"}:
            return "exit"
        if command == "/help":
            _render_session_help(console)
            continue
        if command == "/stats":
            _render_stats(console, stats)
            continue
        if command == "/clear":
            console.clear()
            show_brand(console)
            _render_session_header(console, name, url, model, settings, has_context=bool(context_text))
            continue
        if command == "/context":
            raw_ctx = _safe_input("Reference context (type 'clear' to remove, blank to cancel): ")
            if raw_ctx is not None:
                cleaned_ctx = raw_ctx.strip()
                if cleaned_ctx.lower() == "clear":
                    context_text = ""
                    _print_notice(console, "Cleared RAG reference context.", style="#67e8f9")
                elif cleaned_ctx:
                    context_text = cleaned_ctx
                    _print_notice(console, f"RAG reference context set ({len(context_text)} chars).", style="#5eead4")
            continue
        if command == "/model":
            updated = _safe_input(f"New Model ID [{model}]: ")
            if updated is not None and updated.strip():
                model = updated.strip()
                guard = _build_guard(model, url, key, settings)
                _print_notice(console, f"Switched model to {model}.", style="#5eead4")
            continue
        if command == "/settings":
            _configure_settings(console, settings)
            guard = _build_guard(model, url, key, settings)
            _render_session_header(console, name, url, model, settings, has_context=bool(context_text))
            continue

        started = time.perf_counter()
        if console.is_terminal:
            with console.status(
                f"[bold #5eead4]Checking consistency with {name} ({model})...[/bold #5eead4]",
                spinner="dots",
            ) as status:
                def _update_status(message: str) -> None:
                    status.update(f"[bold #5eead4]{message}[/bold #5eead4]")

                if context_text:
                    reply = guard.chat(question, context=context_text, on_status=_update_status)
                else:
                    reply = guard.chat(question, on_status=_update_status)
        elif context_text:
            reply = guard.chat(question, context=context_text)
        else:
            reply = guard.chat(question)
        elapsed = time.perf_counter() - started

        stats["asked"] = int(stats["asked"]) + 1
        stats["total_latency"] = float(stats["total_latency"]) + elapsed
        if getattr(reply, "was_corrected", False) or getattr(reply, "correction_reason", ""):
            stats["flagged"] = int(stats["flagged"]) + 1
        else:
            stats["verified"] = int(stats["verified"]) + 1

        _render_reply(console, reply, model, elapsed)


def show_menu(start_groq: bool = False) -> None:
    """Display the SYDIX interactive provider menu."""
    console = Console(highlight=False)
    settings = SessionSettings()
    stats = _new_stats()

    show_brand(console)
    first = "1" if start_groq else None

    while True:
        if first is None:
            _render_provider_menu(console, settings)
            raw_choice = _safe_input("Choose a provider (1-8, s/h/a, or 0 to exit): ")
            if raw_choice is None:
                show_goodbye({k: int(v) for k, v in stats.items() if k != "total_latency"}, console)
                return
            choice = raw_choice.strip()
        else:
            choice = first
            first = None

        lowered = choice.lower()
        if lowered in {"0", "q", "quit", "exit"}:
            show_goodbye({k: int(v) for k, v in stats.items() if k != "total_latency"}, console)
            return
        if lowered in {"s", "settings"}:
            _configure_settings(console, settings)
            continue
        if lowered in {"h", "help", "?"}:
            _show_help(console)
            continue
        if lowered in {"a", "about", "credits"}:
            _show_about(console)
            continue

        resolved = PROVIDER_ALIASES.get(lowered, choice)
        if resolved not in PROVIDERS:
            _print_notice(console, "Choose a number from the menu (1-8), s, h, a, or 0.", style="yellow")
            continue

        name, url, _ = PROVIDERS[resolved]
        try:
            outcome = session(resolved, settings=settings, stats=stats, console=console)
            if outcome == "exit":
                show_goodbye({k: int(v) for k, v in stats.items() if k != "total_latency"}, console)
                return
        except (httpx.HTTPStatusError, httpx.RequestError, RuntimeError, ValueError, KeyError, IndexError) as exc:
            headline, detail = _format_provider_error(exc, name, url)
            _print_notice(console, f"{headline}\n{detail}", style="red", title="Connection Error")
