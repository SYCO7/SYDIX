# HalluGuard

HalluGuard is a middleware package that detects and corrects potentially hallucinated LLM responses before returning them to callers. It supports Ollama and OpenAI-compatible endpoints, concurrent detector checks, bounded retry correction, and optional local SQLite pattern memory.

## Requirements

- Python 3.11+
- Ollama for the local usage example

## Install

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
```

Start Ollama and pull a model:

```bash
ollama pull llama3.2
```

## Python usage

```python
from halluguard import HalluGuard

guard = HalluGuard(
    model="ollama/llama3.2",
    detectors=["nli", "self_consistency"],
    max_retries=3,
    memory=True,
)

response = guard.chat("Who invented the telephone?")
print(response.answer)
print(response.was_corrected)
print(response.correction_reason)
```

For an asynchronous application, use `await guard.chat_async(prompt)`.

## CLI

```bash
halluguard run --model ollama/llama3.2 --memory on
```

## Development

```bash
pytest
```
