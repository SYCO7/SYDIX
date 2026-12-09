from types import SimpleNamespace
from unittest.mock import Mock

from typer.testing import CliRunner

from sydix.sdk import menu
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
