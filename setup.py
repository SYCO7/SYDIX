from setuptools import find_packages, setup

setup(
    name="sydix",
    version="0.1.0",
    description="LLM hallucination detection and correction middleware",
    packages=find_packages(),
    python_requires=">=3.11",
    install_requires=[
        "httpx",
        "pydantic>=2",
        "transformers",
        "torch",
        "typer",
        "rich",
        "PyYAML",
    ],
    entry_points={"console_scripts": ["sydix=sydix.sdk.cli:app"]},
)
