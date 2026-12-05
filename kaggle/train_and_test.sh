#!/usr/bin/env bash
# Run from a Kaggle GPU notebook after setup.sh --no-tex --system-site-packages.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
PY=$ROOT/.venv-newclid/bin/python
OUT=${KAGGLE_ARTIFACTS_DIR:-/kaggle/working/zpd-artifacts}

if [ ! -x "$PY" ]; then
  echo "Missing .venv-newclid; first run: bash setup.sh --no-tex --system-site-packages" >&2
  exit 1
fi

"$PY" - <<'PY'
import torch

if not torch.cuda.is_available():
    raise SystemExit("CUDA is unavailable; enable a Kaggle GPU accelerator and rerun.")
print(f"CUDA: {torch.cuda.get_device_name(0)}")
print(f"PyTorch: {torch.__version__}")
PY

mkdir -p "$OUT/small"
echo "Sākas vai turpinās 11 miljonu parametru modeļa apmācība."
"$PY" -m geo_lm.train \
  --config geo-lm/configs/train_small.json \
  --device cuda \
  --out_dir "$OUT/small" \
  --eval_generate 0

echo "Labāko kontrolpunktu novērtē 200 sākotnējās validācijas rindās."
"$PY" geo-lm/scripts/eval_aux.py \
  "$OUT/small/best.pt" \
  --n 200 \
  --beam 4 \
  --out "$OUT/eval_small_val200.json"

echo "Svari, žurnāls un validācijas rezultāts saglabāti $OUT."
