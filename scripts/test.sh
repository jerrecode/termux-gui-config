#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
PYTHONPATH="$PWD/src" python -m unittest discover -s tests -v
