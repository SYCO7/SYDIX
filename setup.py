from setuptools import find_packages, setup

setup(
    name="sydix",
    version="0.1.0",
    description="LLM hallucination detection and correction middleware",
    packages=find_packages(),
    python_requires=">=3.11",
    install_requires=[
        "httpx",
        "typer",
        "rich",
        "PyYAML",
    ],
    extras_require={"nli": ["transformers>=4.40,<5", "torch>=2.6", "sentencepiece", "protobuf"],
                    "dev": ["pytest", "pytest-asyncio", "build"]},
    entry_points={"console_scripts": ["sydix=sydix.sdk.cli:app"]},
)
