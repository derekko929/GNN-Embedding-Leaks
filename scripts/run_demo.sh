#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source .venv/bin/activate
python demo/present.py --results results/enzymes results/comparative results/extra "$@"
