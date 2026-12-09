#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -x .sydix-venv/bin/python ]; then exec .sydix-venv/bin/python bootstrap.py "$@"; fi
exec python3 bootstrap.py "$@"
