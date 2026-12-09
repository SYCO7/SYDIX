from types import SimpleNamespace
from unittest.mock import Mock

from typer.testing import CliRunner

from sydix.sdk import menu
from sydix.sdk.cli import app


def test_menu_navigation():
    result = CliRunner().invoke(app, [], input="bad\n0\n")
    assert result.exit_code == 0
    assert "SSSS" in result.output and "1. Groq" in result.output
    assert "Choose a number" in result.output


def test_groq_session(monkeypatch):
    import sys
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    key_input = Mock(return_value="test-key")
    monkeypatch.setattr(menu.getpass, "getpass", key_input)
    answers = iter(["", "test question", ""])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    guard = Mock()
    guard.chat.return_value = SimpleNamespace(answer="sample", correction_reason="")
    factory = Mock(return_value=guard)
    monkeypatch.setattr(menu, "SYDIX", factory)
    menu.session("1")
    args = factory.call_args.kwargs
    assert args["connector"].base_url == "https://api.groq.com/openai/v1"
    assert args["connector"].api_key == "test-key"
    assert not args["memory"] and args["max_retries"] == 0
    guard.chat.assert_called_once_with("test question")


def test_no_key_in_redirected_input():
    result = CliRunner().invoke(app, ["--groq"], input="0\n")
    assert result.exit_code == 0
    assert "interactive terminal" in result.output
