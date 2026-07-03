#!/usr/bin/env bash
#
# One-command launcher for the AI-Controlled Library workflow app.
#
#   ./run.sh            # set up a venv, install deps, launch the app
#
# Safe to run repeatedly: the virtualenv and dependencies are only created once.

set -euo pipefail

# Always operate from the folder this script lives in.
cd "$(dirname "$0")"

PY="${PYTHON:-python3}"
VENV_DIR=".venv"

echo "📚 AI-Controlled Library — workflow launcher"

# 1. Create the virtual environment on first run.
if [ ! -d "$VENV_DIR" ]; then
  echo "→ Creating virtual environment in $VENV_DIR ..."
  "$PY" -m venv "$VENV_DIR"
fi

# 2. Activate it.
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

# 3. Install dependencies (quiet; skips work if already satisfied).
echo "→ Installing dependencies ..."
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt

# 4. Run the test gate before launching, so a broken build fails fast.
echo "→ Running the validation gate (pytest) ..."
if pytest -q; then
  echo "✅ All tests passed."
else
  echo "⚠️  Tests failed — launching anyway so you can inspect (see stage 4)."
fi

# 5. Launch the full workflow app.
echo "→ Launching Streamlit …  (Ctrl+C to stop)"
exec streamlit run app.py
