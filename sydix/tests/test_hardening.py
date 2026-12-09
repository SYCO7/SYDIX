import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest
from typer.testing import CliRunner

from sydix import SYDIX
from sydix.config import load_config
from sydix.connectors.transport import provider_url
from sydix.sdk.cli import app


@pytest.mark.parametrize("url", [
    "http://example.com/v1", "ftp://localhost", "https://user:pass@example.com",
    "https://example.com/?secret=1", "http://localhost.example.com",
])
def test_unsafe_url(url):
    with pytest.raises(ValueError):
        provider_url(url)


@pytest.mark.parametrize("url", ["http://127.0.0.1:8080", "http://[::1]", "https://example.com/v1"])
def test_allowed_url(url):
    assert provider_url(url) == url


def test_private_defaults(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "config.yaml").write_text("memory: {enabled: true}")
    assert SYDIX().pattern_store is None
    assert not (tmp_path / "sydix.db").exists()
    config = load_config()
    config["detectors"]["nli"]["enabled"] = True
    assert not load_config()["detectors"]["nli"]["enabled"]
    with pytest.raises(FileNotFoundError):
        load_config("missing.yaml")


@pytest.mark.parametrize("settings", [
    "memory: {enabled: 'false'}", "detectors: {fake: {enabled: true}}",
    "detectors: {self_consistency: {samples: 1000}}", "correction: {max_retries: -1}",
])
def test_invalid_config(tmp_path, settings):
    path = tmp_path / "settings.yaml"
    path.write_text(settings)
    with pytest.raises(ValueError):
        SYDIX(config_path=path)


@pytest.mark.asyncio
async def test_failed_detector_withholds_answer():
    class Broken:
        async def detect(self, prompt, response):
            raise ValueError("not available")

    guard = SYDIX(detectors=[Broken()])
    with pytest.raises(RuntimeError, match="answer withheld"):
        await guard.interceptor.intercept("unchecked answer")


@pytest.mark.parametrize("provider", ["ollama", "openai"])
def test_cli_roundtrip(tmp_path, monkeypatch, provider):
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append((self.path, self.headers.get("Authorization"), body))
            message = {"content": "fixture answer"}
            payload = {"message": message} if provider == "ollama" else {"choices": [{"message": message}]}
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(payload).encode())

    monkeypatch.setenv("SYDIX_API_KEY", "test-only")
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        address = f"http://127.0.0.1:{server.server_port}"
        path = tmp_path / "config.yaml"
        path.write_text(f"model:\n  ollama_url: {address}\n  openai_compat_url: {address}/v1\n")
        result = CliRunner().invoke(app, ["run", "--model", provider + "/fixture", "--config", str(path)], input="hello\n")
        assert result.exit_code == 0, result.exception
        assert "fixture answer" in result.output
        assert len(requests) == 3
        for route, auth, body in requests:
            assert route == ("/api/chat" if provider == "ollama" else "/v1/chat/completions")
            assert auth == (None if provider == "ollama" else "Bearer test-only")
            assert body["messages"] == [{"role": "user", "content": "hello"}]
    finally:
        server.shutdown()
        thread.join()
        server.server_close()

@pytest.mark.asyncio
async def test_malformed_verdict_withholds_answer():
    class Broken:
        async def detect(self, prompt, response):
            return None

    guard = SYDIX(detectors=[Broken()])
    with pytest.raises(RuntimeError, match="Invalid detector verdict"):
        await guard.interceptor.intercept("unchecked answer")


@pytest.mark.asyncio
async def test_consistency_scores_the_answer_being_returned():
    from sydix.detectors.self_consistency import SelfConsistency

    class Connector:
        async def chat(self, prompt):
            return "replacement"

    detector = SelfConsistency(Connector(), samples=3, threshold=0.6)
    verdict = await detector.detect("question", "original")
    assert verdict.flagged
