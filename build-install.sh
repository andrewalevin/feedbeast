#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

python -m pip install --upgrade build
rm -rf build dist *.egg-info

python -m build

WHEEL="$(find dist -maxdepth 1 -name '*.whl' -print -quit)"

if [[ -z "$WHEEL" ]]; then
    echo "ERROR: Wheel not found"
    exit 1
fi

python -m pip install --force-reinstall "$WHEEL"
