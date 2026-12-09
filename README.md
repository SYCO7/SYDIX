# SYDIX

SYDIX sits between a Python application and its language model. It checks a proposed answer, asks the model to revise it if a detector flags it, and returns an abstention if the answer still fails after the configured retries. A passing check is **not** proof that an answer is true: a model can repeat the same mistake consistently.

## First run: local Ollama

Use Python 3.11 or later. From a PowerShell terminal:

```powershell
git clone https://github.com/SYCO7/SYDIX.git
cd SYDIX
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -e .
```

With Ollama installed and running on this machine, download the model once and try an interactive prompt:

```powershell
ollama pull llama3.2
.\.venv\Scripts\sydix run --model ollama/llama3.2
```

On macOS/Linux, use `python3 -m venv .venv`, then substitute `.venv/bin/python` and `.venv/bin/sydix` in the commands above. If the provider refuses the connection, check that Ollama is running at `http://localhost:11434` and that the model name matches `ollama list`.

## Python API

```python
from sydix import SYDIX

guard = SYDIX(model="ollama/llama3.2", max_retries=1)
reply = guard.chat("What is the chemical symbol for gold? Reply with the symbol only.")
print(reply.answer)
if reply.was_corrected:
    print(reply.correction_reason)
```

In an async application use `await guard.chat_async(prompt)` instead. A corrected result can be a revised answer **or** the final abstention. A provider or detector error raises an exception rather than returning an unchecked answer.

## Configuration and providers

Built-in defaults do not read files from the working directory. To customize them, copy [config.yaml](config.yaml), edit only the settings you need, and pass its path with `--config` or `SYDIX(config_path=...)`. Explicit SDK arguments take precedence. For an OpenAI-compatible server, for example:

```yaml
model:
  default: openai/my-model
  openai_compat_url: https://llm.example.org/v1
correction:
  max_retries: 1
```

Replace the host and model ID with those of your provider. Set `SYDIX_API_KEY` in your process environment if that endpoint requires a bearer token. Run `sydix run --config provider.yaml` from the activated environment. Only use trusted config files: the selected provider receives prompts, and an OpenAI-compatible provider receives the configured key. Plain HTTP is allowed only for loopback addresses and localhost.

| Detector | Default | What it checks |
| --- | --- | --- |
| Self-consistency | On | Compares the original answer to repeat samples after normalizing case and whitespace. Paraphrases can disagree. |
| NLI | Off | Uses a local classifier to check the prompt/answer pair for contradiction. Install `python -m pip install -e ".[nli]"` and enable `detectors.nli.enabled`. The first run needs access to model weights or a populated local cache. |
| Confidence probe | Off | Asks the same provider to judge its confidence; this is not independent evidence. |

Defaults use three samples and up to three corrections. With self-consistency alone, that means three provider calls on a first-pass acceptance and up to twelve if every attempt is flagged. Reduce samples or retries to limit cost. Use `detectors=[]` only when you deliberately want **no checks**.

## Privacy and migration

Local pattern memory is **off** by default. Turning it on (`memory=True` or `--memory on`) stores the first 120 characters of flagged prompts, detector reasons and flagged answers in an **unencrypted** SQLite database. Set `db_path` to a private location, protect backups, and avoid enabling it for sensitive conversations. Turning memory off does not erase existing files.

**Upgrading from the earlier defaults:** pass your config path explicitly, opt back into memory if appropriate, and install the NLI extra if you relied on that detector. A detector outage is now an error, not a successful check.

## Development and evaluation

```shell
python -m pip install -e ".[dev]"
python -m pytest -q
python -m build
```

Tests include a local HTTP fixture for both provider protocols; they need neither model weights nor API keys. To evaluate your own labeled predictions, call `from sydix import evaluate_predictions` and pass equally sized boolean sequences (`True` means flagged). The returned `.result` includes accuracy, precision, recall, F1 and confusion counts.

## Contributors

- [Disha (@dishaML)](https://github.com/dishaML)
- [@SYCO7](https://github.com/SYCO7)
