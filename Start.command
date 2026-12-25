#!/bin/bash
# Double-click to start. The first run installs what is needed into ./.venv
cd "$(dirname "$0")" || exit 1
pause() { echo; read -r -p "Press Return to close."; }

if [ ! -f .venv/.ready ]; then
  PY=""
  for c in python3.13 python3.12 python3.11 python3.10 python3 \
           /opt/homebrew/bin/python3 /usr/local/bin/python3 /opt/miniconda3/bin/python3; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
      PY="$c"; break
    fi
  done
  if [ -z "$PY" ]; then
    echo "Python 3.10 or newer is needed. Install it from https://www.python.org/downloads/macos/"
    pause; exit 1
  fi
  echo "First run: setting up (needs internet)..."
  "$PY" -m venv .venv && .venv/bin/python -m pip install -r requirements.txt && touch .venv/.ready \
    || { echo "Setup failed."; pause; exit 1; }
fi

.venv/bin/python hr_logger.py
pause
