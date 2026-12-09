from pathlib import Path

from setuptools import find_packages, setup

README = (Path(__file__).resolve().parent / "README.md").read_text(encoding="utf-8")

setup(
    name="sydix",
    version="0.1.0",
    description="LLM hallucination detection and model consistency middleware",
    long_description=README,
    long_description_content_type="text/markdown",
    author="Tanmoy Mondal, Disha Das",
    url="https://github.com/SYCO7/SYDIX",
    license="MIT",
    license_files=["LICENSE"],
    packages=find_packages(),
    python_requires=">=3.11",
    install_requires=[
        "httpx>=0.27",
        "typer>=0.12",
        "rich>=13.7",
        "PyYAML>=6.0",
    ],
    extras_require={
        "nli": ["transformers>=4.40,<5", "torch>=2.6", "sentencepiece", "protobuf"],
        "dev": ["pytest", "pytest-asyncio", "build"],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
    entry_points={"console_scripts": ["sydix=sydix.sdk.cli:app"]},
)
