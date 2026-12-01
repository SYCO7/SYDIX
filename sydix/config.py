import os
from pathlib import Path
from typing import Any, Dict


DEFAULT_CONFIG: Dict[str, Any] = {
    "model": {"default": "ollama/llama3.2", "ollama_url": "http://localhost:11434", "openai_compat_url": "http://localhost:1234/v1"},
    "detectors": {
        "nli": {"enabled": True, "threshold": 0.7, "model": "cross-encoder/nli-deberta-v3-base"},
        "self_consistency": {"enabled": True, "samples": 3, "threshold": 0.67},
        "confidence_probe": {"enabled": False, "threshold": 0.5},
    },
    "correction": {"max_retries": 3},
    "memory": {"enabled": True, "database": "sydix.db"},
}


def _merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    merged = {key: value.copy() if isinstance(value, dict) else value for key, value in base.items()}
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(path: str | os.PathLike[str] | None = None) -> Dict[str, Any]:
    candidates = []
    if path:
        candidates.append(Path(path))
    candidates.append(Path.cwd() / "config.yaml")
    candidates.append(Path(__file__).resolve().parent.parent / "config.yaml")

    selected = next((candidate for candidate in candidates if candidate.is_file()), None)
    if selected is None:
        return DEFAULT_CONFIG.copy()

    try:
        import yaml
    except ImportError:
        return DEFAULT_CONFIG.copy()

    with selected.open("r", encoding="utf-8") as stream:
        loaded = yaml.safe_load(stream) or {}
    if not isinstance(loaded, dict):
        raise ValueError(f"Configuration must be a mapping: {selected}")
    return _merge(DEFAULT_CONFIG, loaded)
