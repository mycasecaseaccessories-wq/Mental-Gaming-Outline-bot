#!/bin/bash
# Auto-install Python dependencies, then launch the bot.
cd "$(dirname "$0")"
pip install -q -r requirements.txt 2>/dev/null || true
exec python3 main.py
