<div align="center">

![SYDIX pixel wordmark in mint, cyan, blue, violet and pink](docs/sydix-logo.svg)

# SYDIX

**Model Consistency & Hallucination Guard Console for LLMs**

[![CI](https://github.com/SYCO7/SYDIX/actions/workflows/ci.yml/badge.svg)](https://github.com/SYCO7/SYDIX/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-5eead4?style=flat-square)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-93c5fd?style=flat-square)](LICENSE)
[![Release v0.1.0](https://img.shields.io/badge/version-v0.1.0-c4b5fd?style=flat-square)](https://github.com/SYCO7/SYDIX/releases)

[Quick Start](#-quick-start-3-commands) · [Commands](#-command-cheat-sheet) · [Interactive Hub](#-interactive-provider-hub) · [Providers](#-supported-providers) · [Python SDK](#-use-in-python) · [Contributors](#-contributors)

</div>

SYDIX checks a language model's answers before showing them to you. By default, it samples multiple responses, checks consistency (and optional NLI/confidence detectors), triggers self-correction retries when configured, or withholds unreliable answers safely.

> [!NOTE]
> **Consistency is not proof:** agreement across samples catches unstable or contradictory answers, but a model can still repeat the same wrong answer. Use `--context` / `/context` when grounding against known facts.

---

## Why SYDIX?

- **Multi-Sample Verification:** `auto` mode requires exact matches for short factual answers (`<= 5` words) and smart token + number + negation consistency for longer answers.
- **8 Providers + Local Ollama:** Works out of the box with Groq, Ollama (no API key), OpenAI, Google Gemini, OpenRouter, NVIDIA NIM, Anthropic compatibility, or any HTTPS OpenAI-compatible server.
- **Rich Terminal Console:** Crisp pixel wordmark, live verification spinner, latency tracking, actionable HTTP diagnostics, and session stats.
- **RAG Grounding & Opt-In Memory:** Attach reference context on the fly (`/context` or `--context`) and optionally learn from prior flagged prompts (`memory=True`).
- **Built-In Resilience:** Loop-aware HTTP connection pooling, bounded `429`/transient retry backoff, and strict HTTPS / credential-free URL checks.

---

## ⚡ Quick Start (3 Commands)

**Prerequisites:** [Python 3.11+](https://www.python.org/downloads/) and [Git](https://git-scm.com/downloads/).  
No manual virtual environment activation, YAML config, or admin terminal required — the launcher installs dependencies once and registers the `sydix` command.

### Windows (PowerShell or Command Prompt)

```powershell
git clone https://github.com/SYCO7/SYDIX.git
cd SYDIX
.\start.cmd
```

*(You can also double-click `start.cmd` in File Explorer after cloning or extracting.)*

### macOS or Linux

```sh
git clone https://github.com/SYCO7/SYDIX.git
cd SYDIX
./start.sh
```

*(If you downloaded a ZIP archive, extract it and run `sh start.sh`.)*

### Launch Anywhere After Setup

Once installed, open any terminal and run:

```console
sydix
```

> [!TIP]
> On Windows, open a fresh terminal if PATH was newly updated. On macOS/Linux, add `export PATH="$HOME/.local/bin:$PATH"` to your shell profile if `sydix` is not found immediately.

---

## 🧰 Command Cheat Sheet

| Command | What it does |
| --- | --- |
| `sydix` | Open the interactive **Provider Hub** |
| `sydix --groq` | Jump straight into Groq setup |
| `sydix run` | Ask a single consistency-checked prompt (`Prompt:`) |
| `sydix run --model ollama/llama3.2` | Run a one-shot prompt against a specific model |
| `sydix run --context "Gold is Au."` | Ground a one-shot prompt with RAG reference text (`-c`) |
| `sydix run --config provider.yaml --memory on` | Use a custom YAML config with flagged-pattern memory enabled |
| `sydix credits` | Display the SYDIX wordmark and developer GitHub links |

---

## 🖥️ Interactive Provider Hub

Run `sydix` to open the Provider Hub:

```text
┌─────────────────────────────── Provider Hub ────────────────────────────────┐
│  Provider                             Mode    Default Model       Auth      │
│  1. Groq                              Hosted  openai/gpt-oss-20b  API Key   │
│  2. Ollama                            Local   llama3.2            No Key    │
│  3. OpenAI                            Hosted  model ID            API Key   │
│  4. Google Gemini                     Hosted  model ID            API Key   │
│  5. OpenRouter                        Hosted  model ID            API Key   │
│  6. NVIDIA NIM                        Hosted  model ID            API Key   │
│  7. Anthropic (compatibility          Hosted  model ID            API Key   │
│  endpoint)                                                                  │
│  8. Custom OpenAI-compatible          Custom  model ID            Optional  │
│  endpoint                                                                   │
│  ─────────────────────────────────────────────────────────────────────────  │
│  Actions: [s] Settings · [h] Help · [a] Contributors & About · [0] Exit     │
│  Session defaults: retries=0 · memory=off · mode=auto · 3 checks/question   │
└───────────────────── Select 1-8 or type provider name ──────────────────────┘
```

### Hub Shortcuts
- **`1`–`8`** (or type a name like `groq`, `ollama`, `openai`, `gemini`): Start an interactive Q&A session.
- **`s`**: Configure session defaults — self-correction retries (`0`–`3`), local memory (`on`/`off`), and consistency mode (`auto`/`exact`/`similarity`).
- **`h`**: View quick-start guide and HTTP troubleshooting tips.
- **`a`**: View pipeline architecture and developer links.
- **`0`**: Exit and print your session summary + contributor credits.

### In-Session Slash Commands

While chatting at `Question:`, use any of these commands:

| Command | Action |
| --- | --- |
| `/help` | Show all session commands |
| `/stats` | View questions checked, verified, flagged/withheld, and average latency |
| `/model` | Switch the active model ID without re-entering your API key |
| `/context` | Set or `clear` RAG reference context for grounded answers |
| `/settings` | Adjust retries (`0`–`3`), memory (`on`/`off`), and mode (`auto`/`exact`/`similarity`) |
| `/clear` | Clear the terminal and redraw the SYDIX header |
| `/back` *(or blank Enter)* | Return to the Provider Hub |
| `/exit` | Exit SYDIX and display session summary |

---

## 🌐 Supported Providers

If a provider's environment variable is already set, **press Enter** at the API key prompt to reuse it automatically (keys are never saved to disk).

| # | Provider | Mode | Auto-Detected Env Var | Notes |
| --- | --- | --- | --- | --- |
| `1` | **Groq** | Hosted | `GROQ_API_KEY` | Suggested model: `openai/gpt-oss-20b` ([keys](https://console.groq.com/keys)) |
| `2` | **Ollama** | Local | *None needed* | Run `ollama pull llama3.2` once ([download](https://ollama.com/download)) |
| `3` | **OpenAI** | Hosted | `OPENAI_API_KEY` | Standard OpenAI Chat Completions |
| `4` | **Google Gemini** | Hosted | `GEMINI_API_KEY` | Gemini OpenAI-compatible endpoint |
| `5` | **OpenRouter** | Hosted | `OPENROUTER_API_KEY` | Multi-provider model routing |
| `6` | **NVIDIA NIM** | Hosted | `NVIDIA_API_KEY` | Hosted NIM chat endpoints |
| `7` | **Anthropic (compat)** | Hosted | `ANTHROPIC_API_KEY` | Compatibility endpoint (native Messages headers not supported) |
| `8` | **Custom endpoint** | Custom | `SYDIX_API_KEY` | Any OpenAI-compatible API (remote URLs must use `https://`) |

---

## 🐍 Use in Python

```python
from sydix import SYDIX

guard = SYDIX(model="ollama/llama3.2", max_retries=1)

# Standard consistency-checked chat
reply = guard.chat("What is the chemical symbol for gold? Reply with the symbol only.")
print(reply.answer)
if reply.was_corrected:
    print("Note:", reply.correction_reason)

# RAG-grounded check with reference context
grounded = guard.chat(
    "What is the boiling point?",
    context="At 1 atm pressure, pure water boils at 100 degrees Celsius.",
)
print(grounded.answer)
```

For async applications, call `await guard.chat_async(...)` and `await guard.aclose()`.  
See the [Advanced Setup & SDK Guide](docs/advanced.md) for YAML configuration, enabling the local NLI classifier (`pip install -e ".[nli]"`), evaluation helpers (`evaluate_predictions`), and security details.

---

## 🛠️ Troubleshooting & Privacy

| Symptom | Fix |
| --- | --- |
| **HTTP `401` / `403`** | Verify your API key belongs to the selected provider and has access to the model. |
| **HTTP `404`** | Double-check the exact model ID in your provider's model catalog. |
| **HTTP `429`** | SYDIX runs up to 3 calls per question by default (more if retries > 0). Wait briefly or check account quota. |
| **Ollama connection refused** | Start Ollama (`ollama serve`) and confirm your model exists via `ollama list`. |
| **Privacy & Keys** | Interactive keys live in memory only for the current session. Local SQLite memory (`sydix.db`) is **off** by default. |

---

## 👥 Contributors

<table>
  <tr>
    <td align="center">
      <a href="https://github.com/SYCO7"><strong>Tanmoy Mondal</strong></a><br />
      <sub><code>@SYCO7</code></sub>
    </td>
    <td align="center">
      <a href="https://github.com/dishaML"><strong>Disha Das</strong></a><br />
      <sub><code>@dishaML</code></sub>
    </td>
  </tr>
</table>

---

## 📄 License

Released under the [MIT License](LICENSE).
