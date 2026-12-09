# SYDIX

SYDIX checks a language model's answer before showing it to you. By default, it asks the same question several times and compares the answers. If they disagree, it asks for a revision; if the checks still fail, it declines to give an answer. **Consistency is not proof:** a model can repeat the same wrong answer.

**Choose how to start:** [Run locally with Ollama](#option-a-run-locally-with-ollama) if you don't want an API key or provider charges. [Use a hosted API](#option-b-use-a-hosted-api) if you already have a key and don't want to download a model. Both options use the same installation below.

## 1. Install SYDIX

You'll need [Python 3.11 or newer](https://www.python.org/downloads/) and [Git](https://git-scm.com/downloads). Open a terminal and run **one** block for your system. Already cloned the project? Start in the existing SYDIX folder and skip the first two lines.

**Windows (PowerShell)**

```powershell
git clone https://github.com/SYCO7/SYDIX.git
cd SYDIX
py -3 -m venv .venv
.\.venv\Scripts\python -m pip install -e .
.\.venv\Scripts\sydix run --help
```

**macOS or Linux**

```sh
git clone https://github.com/SYCO7/SYDIX.git
cd SYDIX
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/sydix run --help
```

If you see options for `--model`, `--memory`, and `--config`, you're ready. Keep using this terminal in the project folder. No environment activation is required.

## Option A: Run locally with Ollama

1. [Install and start Ollama](https://ollama.com/download). If you're using a terminal-only installation, run `ollama serve` in a second terminal and leave it open.
2. Download the example model once: `ollama pull llama3.2`.
3. Start SYDIX using the command for your system:

| Windows PowerShell | macOS or Linux |
| --- | --- |
| `.\.venv\Scripts\sydix run` | `.venv/bin/sydix run` |

At `Prompt:`, type the question and press Enter. For example, a first-pass result might look like this:

```text
Prompt: What is the chemical symbol for gold? Reply with the symbol only.
Au
Corrected: False
```

`False` means the original answer passed the checks. `True` means it was flagged: look below the answer for the reason. The result can be a revised answer or a message saying it could not be verified. Run the command again for another question.

## Option B: Use a hosted API

You don't need Ollama for this path. You'll need **three things from the same provider**: an API key, a text-chat model ID your account can access, and the provider's base URL. A free tier works the same way as a paid plan; limits and charges are set by the provider.

**1. Create a file called `provider.yaml`** in the SYDIX folder. Paste this example for Groq. Replace `YOUR_MODEL_ID` with the exact ID from your provider's model list. If you aren't using Groq, replace the URL too.

```yaml
model:
  default: openai/YOUR_MODEL_ID
  openai_compat_url: https://api.groq.com/openai/v1
correction:
  max_retries: 0
```

Keep the first `openai/` even for other providers: it selects the **request format**, not the company. If a model ID contains a slash, keep the whole ID after that prefix. Don't append `/chat/completions` to the base URL; SYDIX adds it.

| Provider and setup docs | Base URL for text chat |
| --- | --- |
| [Groq](https://console.groq.com/docs/openai) | `https://api.groq.com/openai/v1` |
| [OpenAI](https://platform.openai.com/docs/api-reference/chat/create) | `https://api.openai.com/v1` |
| [Google Gemini](https://ai.google.dev/gemini-api/docs/openai) | `https://generativelanguage.googleapis.com/v1beta/openai` |
| [OpenRouter](https://openrouter.ai/docs/quickstart) | `https://openrouter.ai/api/v1` |
| [NVIDIA hosted NIM](https://build.nvidia.com/) | `https://integrate.api.nvidia.com/v1` for compatible hosted chat models |
| [Anthropic Claude](https://platform.claude.com/docs/en/cli-sdks-libraries/libraries/openai-sdk) | Compatibility layer: `https://api.anthropic.com/v1`. Limited support; SYDIX doesn't implement native Messages or custom workspace headers. |

Other endpoints must accept OpenAI-style text Chat Completions and bearer-key authentication (or no authentication). The adapters are tested with local test servers, not live accounts at every provider.

**2. Enter your key and run.** These commands prompt for the key without displaying it or putting it in shell history. Paste it at the hidden prompt and press Enter. **Only use a config you trust:** its URL controls where your key and prompts go. Don't put keys in YAML, code, or Git.

**Windows (PowerShell)**

```powershell
$secret = Read-Host "Provider API key" -AsSecureString
$env:SYDIX_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
.\.venv\Scripts\sydix run --config provider.yaml
```

**macOS or Linux (Bash or Zsh)**

```sh
export SYDIX_API_KEY="$(.venv/bin/python -c 'from getpass import getpass; print(getpass("Provider API key: "))')"
.venv/bin/sydix run --config provider.yaml
```

When you see `Prompt:`, try the gold question above. **Cost:** this starter config makes three requests per prompt with the default detector, but doesn't request a revision. If flagged, it declines to answer. Without that retry override, SYDIX can make up to **12 requests** with its default settings. When switching providers, change **both** the key and URL. When finished, close the terminal to discard its environment key.

## Use SYDIX in Python

Save this as `first_chat.py` in the project folder. For local Ollama, use `SYDIX()`; for a hosted provider, use `SYDIX(config_path="provider.yaml")` in the same terminal where you set your key.

```python
from sydix import SYDIX

guard = SYDIX()
reply = guard.chat("What is the chemical symbol for gold? Reply with the symbol only.")
print(reply.answer)
if reply.was_corrected:
    print(reply.correction_reason)
```

Run `.\.venv\Scripts\python first_chat.py` on Windows or `.venv/bin/python first_chat.py` on macOS/Linux. Inside an async function, use `reply = await guard.chat_async(prompt, context=...)` and call `await guard.aclose()` when done.

## Troubleshooting

| What you see | What to check |
| --- | --- |
| Python version error during install | Check `py -3 --version` or `python3 --version`. Create the virtual environment with Python 3.11 or newer. |
| Local connection refused | Start Ollama, then run `ollama list`. If `llama3.2` isn't listed, run `ollama pull llama3.2`. |
| Hosted setup still tries localhost | Pass `--config provider.yaml` and keep the `openai/` prefix. SYDIX doesn't automatically read YAML from the current folder. |
| `401` or `403` | Check the key belongs to the configured host, was set in this terminal, and has access to the model. Don't share the key when reporting errors. |
| `404` or model not found | Copy the exact model ID from your account. Use the base URL from the table, not the full chat endpoint. |
| `429` | Check the provider's rate limit and remaining quota before retrying. One SYDIX prompt can make several calls. |

## Settings, privacy, and development

- **Settings:** [config.yaml](../config.yaml) lists the defaults. Load a trusted file explicitly using `--config` or `config_path`. Self-consistency is on (`mode: auto`, `similarity_threshold: 0.65`, supporting `auto`, `exact`, or `similarity`); the confidence probe and local NLI (contradiction) classifier are off. To enable NLI, install the `.[nli]` extra, enable `detectors.nli.enabled`, and allow the first model download.
- **RAG context:** pass `--context "..."` (`-c`) to `sydix run`, use `/context` in the interactive menu, or pass `context="..."` to `guard.chat()` / `guard.chat_async()`.
- **Privacy:** local memory is off by default. `--memory on` stores parts of flagged prompts, flagged answers, and reasons in an **unencrypted** SQLite file. Turning it off doesn't delete old records. Memory settings do not change what a hosted provider receives.
- **Tests:** using the same virtual environment's Python, run `python -m pip install -e ".[dev]"`, then `python -m pytest -q`. Tests need no API keys or model downloads. Build the distribution with `python -m build`.
- **Evaluation:** `evaluate_predictions(expected, predicted)` compares boolean labels (`True` = flagged) and returns precision, recall, F1, accuracy, and confusion counts.

## Collaborators

- [Disha Das (@dishaML)](https://github.com/dishaML)
- [Tanmoy Mondal (@SYCO7)](https://github.com/SYCO7)
