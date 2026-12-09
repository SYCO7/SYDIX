# SYDIX

![SYDIX pixel wordmark in mint, cyan, blue, violet and pink](docs/sydix-logo.svg)

Ask a model a question from a terminal menu. SYDIX compares its answers and declines to return one if they disagree. Agreement is a consistency check, not proof that the answer is true.

## Start in three commands

Install [Python 3.11+](https://www.python.org/downloads/) and [Git](https://git-scm.com/downloads/) first. Run the block for your computer. The launcher installs dependencies on its first run and opens the menu. No activation, YAML file, or administrator terminal needed.

**Windows (PowerShell or Command Prompt)**

```powershell
git clone https://github.com/SYCO7/SYDIX.git
cd SYDIX
.\start.cmd
```

**macOS or Linux**

```sh
git clone https://github.com/SYCO7/SYDIX.git
cd SYDIX
./start.sh
```

**Already downloaded it?** Just run the last command from the SYDIX folder. On Windows you can also double-click **start.cmd** in File Explorer. If you downloaded a ZIP on macOS/Linux, extract it and use `sh start.sh`.

**After installation, type just:**

```console
sydix
```

This opens the interactive **Provider Hub** without activating an environment or using a path prefix. Keep the project folder in place. If the installer adds a new Windows PATH entry, open a fresh terminal first. On macOS/Linux, if needed, add `export PATH="$HOME/.local/bin:$PATH"` to your shell profile and run it in your current shell.

## Your first question with Groq

1. Choose **1. Groq** (or type `groq`, or launch directly with `sydix --groq`). If you need a key, create one in the [Groq console](https://console.groq.com/keys).
2. At **Groq API key (visible on screen):**, paste your key and press Enter (if `GROQ_API_KEY` is already set in your environment, press Enter to reuse it). The terminal shows a typed key as you paste it. Avoid screen sharing or screenshots; the key can remain in terminal scrollback. SYDIX does not save it to a file.
3. At **Model ID**, press Enter for the suggested model, or enter a [Groq model ID](https://console.groq.com/docs/models) available to your account.
4. At **Question:**, try `What is the chemical symbol for gold? Reply with the symbol only.`
   - Use in-session commands anytime: `/help`, `/stats`, `/model` (switch model without re-entering your key), `/context` (attach RAG reference text), `/settings` (retries, memory, and `auto`/`exact`/`similarity` matching mode), `/clear`, `/back` (or blank Enter), and `/exit`.
   - From the main **Provider Hub**, press `s` to adjust session retries/memory/mode, `h` for quick troubleshooting, `a` for project info and contributors, or `0` to exit cleanly.

Opening the menu or entering a key doesn't send a question. By default, each question in the menu makes up to **three** calls to the selected provider. Its usual limits and charges apply. Local conversation storage is off by default.

## Other ways to run

- **No API key:** install and start [Ollama](https://ollama.com/download), run `ollama pull llama3.2` once, then choose **2. Ollama** and accept the suggested model.
- **Other hosted providers:** pick OpenAI, Google Gemini, OpenRouter, NVIDIA NIM, or the Anthropic compatibility endpoint (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `NVIDIA_API_KEY`, and `ANTHROPIC_API_KEY` are auto-detected if set in your environment). Use a key and a text-chat model ID from the **same** provider. Anthropic's native Messages API and keys requiring extra workspace headers are not supported.
- **Custom server:** choose **8**, enter a trusted OpenAI-compatible base URL, then its key (or press Enter if no key is required). The displayed host receives your questions and key. Remote URLs must use HTTPS.
- **One-shot CLI & credits:** run `sydix run` (optionally with `--context "..."`) for a single prompt without the interactive hub, or `sydix credits` to view the SYDIX banner and developer links.
- **Python, YAML, or automation:** see the [advanced setup and SDK guide](docs/advanced.md).

**Trouble connecting?** For HTTP 401/403, recheck the provider and key; for 404, check the model ID; for 429, check quota. If Ollama refuses the connection, start Ollama and check `ollama list`. If first-time installation fails, check your Python version and internet connection, then rerun the launcher.

## Collaborators

- [Tanmoy Mondal (@SYCO7)](https://github.com/SYCO7)
- [Disha Das (@dishaML)](https://github.com/dishaML)

## License

Released under the [MIT License](LICENSE).
