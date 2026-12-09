from io import StringIO
from types import SimpleNamespace
from unittest.mock import Mock

from rich.console import Console
from typer.testing import CliRunner

from sydix.sdk import brand, cli, menu
from sydix.sdk.cli import app


def test_menu_navigation():
    result = CliRunner().invoke(app, [], input="bad\n0\n")
    assert result.exit_code == 0
    assert "SYDIX" in result.output and "Tanmoy Mondal" in result.output and "Disha Das" in result.output and "1. Groq" in result.output
    assert "Choose a number" in result.output


def test_groq_session(monkeypatch):
    import sys
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    key_input = Mock(side_effect=["test-key", "", "test question", ""])
    monkeypatch.setattr("builtins.input", key_input)
    guard = Mock()
    guard.chat.return_value = SimpleNamespace(answer="sample", correction_reason="")
    factory = Mock(return_value=guard)
    monkeypatch.setattr(menu, "SYDIX", factory)
    menu.session("1")
    assert key_input.call_args_list[0].args == ("Groq API key (visible on screen): ",)
    args = factory.call_args.kwargs
    assert args["connector"].base_url == "https://api.groq.com/openai/v1"
    assert args["connector"].api_key == "test-key"
    assert not args["memory"] and args["max_retries"] == 0
    guard.chat.assert_called_once_with("test question")


def test_no_key_in_redirected_input():
    result = CliRunner().invoke(app, ["--groq"], input="0\n")
    assert result.exit_code == 0
    assert "interactive terminal" in result.output


def test_menu_help_about_and_settings():
    result = CliRunner().invoke(app, [], input="h\na\ns\n2\non\nsimilarity\n0\n")
    assert result.exit_code == 0
    assert "Quick Guide & Troubleshooting" in result.output
    assert "About SYDIX" in result.output
    assert "https://github.com/SYCO7" in result.output
    assert "https://github.com/dishaML" in result.output
    assert "Session Settings" in result.output
    assert "mode=similarity" in result.output
    assert "Thank you for using SYDIX." in result.output


def test_brand_ascii_and_compact_fallback():
    class AsciiBuffer(StringIO):
        encoding = "ascii"

    buf = AsciiBuffer()
    ascii_console = Console(file=buf, width=48, highlight=False)
    brand.show_brand(ascii_console)
    output = buf.getvalue()
    assert "S  Y  D  I  X" in output
    assert "Tanmoy Mondal" in output
    assert "Disha Das" in output

    ascii_lines = brand.build_wordmark(unicode_mode=False)
    assert len(ascii_lines) == 7
    assert "##" in ascii_lines[0].plain


def test_session_slash_commands_and_env_key(monkeypatch):
    import sys

    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setenv("GROQ_API_KEY", "env-secret")
    inputs = Mock(
        side_effect=[
            "",
            "",
            "/help",
            "/context",
            "Gold symbol is Au.",
            "What is gold?",
            "/stats",
            "/model",
            "llama-3.3-70b-versatile",
            "/exit",
        ]
    )
    monkeypatch.setattr("builtins.input", inputs)
    guard = Mock()
    guard.chat.return_value = SimpleNamespace(
        answer="Au",
        was_corrected=False,
        correction_reason="",
    )
    factory = Mock(return_value=guard)
    monkeypatch.setattr(menu, "SYDIX", factory)

    buf = StringIO()
    test_console = Console(file=buf, width=90, highlight=False)
    outcome = menu.session("1", console=test_console)

    assert outcome == "exit"
    assert factory.call_count == 2
    assert factory.call_args_list[0].kwargs["connector"].api_key == "env-secret"
    assert factory.call_args_list[1].kwargs["model"] == "llama-3.3-70b-versatile"
    guard.chat.assert_called_once_with("What is gold?", context="Gold symbol is Au.")
    rendered = buf.getvalue()
    assert "Session Commands" in rendered
    assert "RAG reference context set" in rendered
    assert "Verified Consistent" in rendered
    assert "Questions: 1" in rendered


def test_cli_credits_and_run_formatting(monkeypatch):
    version_result = CliRunner().invoke(app, ["--version"])
    assert version_result.exit_code == 0
    assert "SYDIX " in version_result.output

    credits_result = CliRunner().invoke(app, ["credits"])
    assert credits_result.exit_code == 0
    assert "https://github.com/SYCO7" in credits_result.output
    assert "https://github.com/dishaML" in credits_result.output

    guard = Mock()
    guard.model = "ollama/test"
    guard.chat.return_value = SimpleNamespace(
        answer="Au [not markup]",
        was_corrected=False,
        correction_reason="",
    )
    monkeypatch.setattr(cli, "SYDIX", Mock(return_value=guard))

    run_result = CliRunner().invoke(app, ["run"], input="symbol for gold?\n")
    assert run_result.exit_code == 0
    assert "Au [not markup]" in run_result.output
    assert "Corrected: False" in run_result.output
