#!/usr/bin/env bash
# Reproducible CPU-only Newclid setup used for step 1.
# Creates .venv-newclid (or ZPD_VENV) and clones the Newclid repo into
# third_party/ for its example problem files.
set -euo pipefail
cd "$(dirname "$0")/.."
VENV_DIR=${ZPD_VENV:-.venv-newclid}
SOLVER_PY="$VENV_DIR/bin/python"
VENV_ARGS=()
for a in "$@"; do
  case "$a" in
    --system-site-packages) VENV_ARGS+=(--system-site-packages) ;;
    *) echo "unknown option: $a" >&2; exit 2 ;;
  esac
done
if [ -x "$SOLVER_PY" ]; then
  if [ ! -f "$VENV_DIR/pyvenv.cfg" ]; then
    printf '%s is a Python installation. Set ZPD_VENV to a virtual environment path.\n' "$VENV_DIR" >&2
    exit 1
  fi
else
  if [ -e "$VENV_DIR/pyvenv.cfg" ] || [ -L "$SOLVER_PY" ] || [ -L "$VENV_DIR" ]; then
    printf 'The environment at %s has no executable Python. Set ZPD_VENV to a new path.\n' "$VENV_DIR" >&2
    exit 1
  fi
  PY=${PYTHON:-}
  if [ -z "$PY" ]; then
    for c in python3.13 /usr/local/python/3.13*/bin/python3.13 python3.12 python3.11; do
      if command -v "$c" >/dev/null 2>&1; then PY=$c; break; fi
    done
  fi
  [ -n "$PY" ] || { echo "need Python 3.11-3.13 (set PYTHON=...)" >&2; exit 1; }
  "$PY" -m venv "${VENV_ARGS[@]}" "$VENV_DIR"
  "$SOLVER_PY" -m pip install --upgrade pip
fi
# py-yuclid ships the C++ `yuclid` DDAR binary as a prebuilt wheel.
# pyyaml is imported by newclid but missing from its 3.0.1 metadata.
"$SOLVER_PY" -m pip install "newclid[yuclid]==3.0.1" pyyaml
bash ddar/fetch_datasets.sh
printf 'Done. Run: source %q && python -m ddar.run_examples\n' "$VENV_DIR/bin/activate"
