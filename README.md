# SYDIX

SYDIX is a middleware package that detects and corrects potentially hallucinated LLM responses before returning them to callers. It supports Ollama and OpenAI-compatible endpoints, concurrent detector checks, bounded retry correction, and optional local SQLite pattern memory.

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
from sydix import SYDIX

guard = SYDIX(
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

## Configuration

SYDIX loads `config.yaml` from the current directory or the package directory.
You can also pass `config_path="path/to/config.yaml"`.

## SQLite memory

Enable persistent pattern memory with `memory=True` (the default). Use
`db_path` to choose a database location:

```python
guard = SYDIX(model="ollama/llama3.2", db_path="patterns.db")
matches = guard.pattern_store.search("telephone")
```

## Evaluation

Evaluate detector predictions with standard classification metrics:

```python
from sydix import evaluate_predictions

report = evaluate_predictions(
    expected=[True, False, True],
    predicted=[True, False, False],
)
print(report.result.precision)
print(report.result.recall)
print(report.result.f1)
```

## CLI

```bash
sydix run --model ollama/llama3.2 --memory on
```

## Development

```bash
pytest
```
