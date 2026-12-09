"""Install once into a project-local environment, then start the CLI."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import venv

from command_install import register


def main():
    if sys.version_info < (3, 11):
        sys.exit("Please install Python 3.11 or newer and restart SYDIX.")
    root = Path(__file__).resolve().parent
    env = root / ".sydix-venv"
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.exists():
        print("First run: creating the SYDIX environment...", flush=True)
        venv.EnvBuilder(with_pip=True).create(env)
    marker = env / ".sydix-install"
    version = hashlib.sha256((root / "setup.py").read_bytes() +
                             (root / "pyproject.toml").read_bytes()).hexdigest()
    if not marker.exists() or marker.read_text() != version:
        print("Installing SYDIX dependencies...", flush=True)
        subprocess.run([str(python), "-m", "pip", "install", "-e", str(root)], check=True)
        marker.write_text(version)
    register(env)
    args = [str(python), "-m", "sydix.sdk.cli", *sys.argv[1:]]
    if os.name != "nt":
        os.execv(args[0], args)
    return subprocess.call(args)


if __name__ == "__main__":
    sys.exit(main())
