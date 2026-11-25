#!/usr/bin/env bash
# Run the proposer benchmark with an activated solver environment.
set -euo pipefail
cd "$(dirname "$0")/.."

PY=${PYTHON:-${VIRTUAL_ENV:+$VIRTUAL_ENV/bin/python}}
PY=${PY:-${ZPD_VENV:-.venv-newclid}/bin/python}
if ! command -v "$PY" >/dev/null; then
  printf 'Solver Python not found. Run bash setup.sh --no-tex --system-site-packages or set PYTHON to the solver interpreter.\n' >&2
  exit 1
fi

export PYTHONPATH="$PWD/kaggle${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
exec "$PY" -m zpd_accel.comparison "$@"
