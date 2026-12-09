"""Expose just the SYDIX executable, never the private environment's Python."""
import os
from pathlib import Path
import shlex
import subprocess


def register(env):
    if os.name == "nt":
        local = Path(os.environ["LOCALAPPDATA"])
        # Prefer an existing user-owned Python Scripts directory on PATH, so
        # even an already-open PowerShell can discover the command immediately.
        candidates = [Path(s.strip('"')) for s in os.get_exec_path() if s]
        folder = next((p for p in candidates if p.resolve().is_relative_to(local / "Programs" / "Python")
                       and p.name.lower() == "scripts" and p.is_dir()
                       and not (p / "sydix.exe").exists()), local / "SYDIX" / "bin")
        target = folder / "sydix.cmd"
        content = '@echo off\nrem SYDIX managed launcher\n"' + str(env / "Scripts" / "sydix.exe").replace("%", "%%") + '" %*\n'
    else:
        folder = Path.home() / ".local" / "bin"
        target = folder / "sydix"
        content = "#!/bin/sh\n# SYDIX managed launcher\nexec " + shlex.quote(str(env / "bin" / "sydix")) + ' "$@"\n'
    folder.mkdir(parents=True, exist_ok=True)
    markers = {"rem SYDIX managed launcher", "# SYDIX managed launcher"}
    if target.is_symlink() or (target.exists() and (
        not target.is_file() or not markers.intersection(target.read_text(errors="replace").splitlines()[:2])
    )):
        print(f"Leaving existing command untouched: {target}")
        return
    if not target.exists() or target.read_text() != content:
        target.write_text(content)
    if os.name != "nt":
        target.chmod(0o755)
    if folder not in [Path(p.strip('"')) for p in os.get_exec_path() if p]:
        if os.name == "nt":
            script = """$d=$env:SYDIX_BIN; $p=[Environment]::GetEnvironmentVariable('Path','User');
if (($p -split ';') -notcontains $d) { [Environment]::SetEnvironmentVariable('Path',((([string]$p).TrimEnd(';')+';'+$d).TrimStart(';')),'User') }"""
            subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script], env={**os.environ, "SYDIX_BIN": str(folder)}, check=True)
            print("Open a new terminal to use the sydix command.")
        else:
            print('To use sydix, add this to your shell profile and run it now: export PATH="$HOME/.local/bin:$PATH"')
