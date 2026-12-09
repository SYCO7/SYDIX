from copy import deepcopy
import os
from pathlib import Path
from typing import Any, Dict


DEFAULT_CONFIG: Dict[str, Any] = {
    "model": {"default": "ollama/llama3.2", "ollama_url": "http://localhost:11434", "openai_compat_url": "http://localhost:1234/v1"},
    "detectors": {
        "nli": {"enabled": False, "threshold": 0.7, "model": "cross-encoder/nli-deberta-v3-base"},
        "self_consistency": {
            "enabled": True,
            "samples": 3,
            "threshold": 0.67,
            "mode": "auto",
            "similarity_threshold": 0.65,
        },
        "confidence_probe": {"enabled": False, "threshold": 0.5},
    },
    "correction": {"max_retries": 3},
    "memory": {"enabled": False, "database": "sydix.db"},
}


def _merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(path: str | os.PathLike[str] | None = None) -> Dict[str, Any]:
    if path is None:
        return deepcopy(DEFAULT_CONFIG)

    import yaml

    selected = Path(path)
    with selected.open("r", encoding="utf-8") as stream:
        loaded = yaml.safe_load(stream)
    if loaded is None:
        loaded = {}
    if not isinstance(loaded, dict):
        raise ValueError(f"Configuration must be a mapping: {selected}")

    def validate_keys(values, schema, prefix=""):
        for key, value in values.items():
            name = f"{prefix}{key}"
            if key not in schema:
                raise ValueError(f"Unknown setting: {name}")
            expected = schema[key]
            if isinstance(expected, dict) and isinstance(value, dict):
                validate_keys(value, expected, name + ".")
            elif type(value) is type(expected) or (type(expected) is float and type(value) is int):
                if key in {"threshold", "similarity_threshold"} and not 0 <= value <= 1:
                    raise ValueError(f"{name} must be between 0 and 1")
                if key == "samples" and not 1 <= value <= 10:
                    raise ValueError(f"{name} must be between 1 and 10")
                if key == "mode" and value not in {"auto", "exact", "similarity"}:
                    raise ValueError(f"{name} must be auto, exact, or similarity")
            else:
                raise ValueError(f"Invalid type for {name}")

    validate_keys(loaded, DEFAULT_CONFIG)
    return _merge(DEFAULT_CONFIG, loaded)
