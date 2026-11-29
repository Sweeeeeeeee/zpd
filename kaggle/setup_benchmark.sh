#!/usr/bin/env bash
# Install just the proposer comparison dependencies from a handoff bundle.
set -euo pipefail
cd "$(dirname "$0")/.."

VENV=${ZPD_VENV:-.venv-newclid}
HOST_PY=${PYTHON:-python3}
SOLVER_PY="$VENV/bin/python"
VENV_OPTIONS=(--system-site-packages)
PIP=("$SOLVER_PY" -m pip)
if [[ "${ZPD_USE_HOST_PIP:-0}" == 1 ]]; then
    # Some hosted images ship pip without the ensurepip bootstrap.
    VENV_OPTIONS+=(--without-pip)
    PIP=("$HOST_PY" -m pip --python "$SOLVER_PY")
fi
if [[ ! -x "$VENV/bin/python" ]]; then
    if [[ -e "$VENV/pyvenv.cfg" || -L "$VENV/bin/python" || -L "$VENV" ]]; then
        printf 'Unusable environment at %s. Set ZPD_VENV to a new path.\n' "$VENV" >&2
        exit 1
    fi
    "$HOST_PY" -m venv "${VENV_OPTIONS[@]}" "$VENV"
fi
if [[ ! -f "$VENV/pyvenv.cfg" ]]; then
    printf 'Expected a virtual environment at %s.\n' "$VENV" >&2
    exit 1
fi

"$SOLVER_PY" -c 'import torch; print(f"PyTorch {torch.__version__}, CUDA available: {torch.cuda.is_available()}")' || {
    printf 'This benchmark needs PyTorch in its Python environment. On Kaggle, select a runtime with PyTorch before setup.\n' >&2
    exit 1
}
"${PIP[@]}" install 'newclid[yuclid]==3.0.1' pyyaml 'transformers==4.52.4' safetensors matplotlib -e geo-lm
if [[ ! -s data/genesisgeo/train.txt ]]; then
    gunzip -kf data/genesisgeo/train.txt.gz
fi
printf 'Activate this environment with:\n  source %q\n' "$VENV/bin/activate"
