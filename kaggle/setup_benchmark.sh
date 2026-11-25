#!/usr/bin/env bash
# Install just the proposer comparison dependencies from a handoff bundle.
set -euo pipefail
cd "$(dirname "$0")/.."

VENV=${ZPD_VENV:-.venv-newclid}
if [[ ! -x "$VENV/bin/python" ]]; then
    if [[ -e "$VENV/pyvenv.cfg" || -L "$VENV/bin/python" || -L "$VENV" ]]; then
        printf 'Unusable environment at %s. Set ZPD_VENV to a new path.\n' "$VENV" >&2
        exit 1
    fi
    "${PYTHON:-python3}" -m venv --system-site-packages "$VENV"
fi
if [[ ! -f "$VENV/pyvenv.cfg" ]]; then
    printf 'Expected a virtual environment at %s.\n' "$VENV" >&2
    exit 1
fi

SOLVER_PY="$VENV/bin/python"
"$SOLVER_PY" -c 'import torch; print(f"PyTorch {torch.__version__}, CUDA available: {torch.cuda.is_available()}")' || {
    printf 'This benchmark needs PyTorch in its Python environment. On Kaggle, select a runtime with PyTorch before setup.\n' >&2
    exit 1
}
"$SOLVER_PY" -m pip install 'newclid[yuclid]==3.0.1' pyyaml 'transformers==4.52.4' safetensors matplotlib -e geo-lm
if [[ ! -s data/genesisgeo/train.txt ]]; then
    gunzip -kf data/genesisgeo/train.txt.gz
fi
printf 'Activate this environment with:\n  source %q\n' "$VENV/bin/activate"
