#!/bin/bash
# Fail fast: dependency installation errors must stop startup.
set -euo pipefail
cd "$(dirname "$0")"
python3 -m pip install -r requirements.txt
exec python3 main.py
