#!/usr/bin/env bash
# One-shot setup of a fresh Codespace (or any Debian/Ubuntu machine) for this repo.
# Runs automatically when a Codespace is created (.devcontainer/devcontainer.json);
# Reruns reuse the environment and training split and run the tests again.
#
#   bash setup.sh               Python env, data, paper/slide/poster build tools, tests
#   bash setup.sh --no-tex      skip document build tools (only needed to build zpd_darbs/)
#   bash setup.sh --extract     also install soffice/pdftotext/antiword/catdoc
#                               (only needed to rerun the Latvian import, bench/latvia/)
# Set ZPD_VENV to use a different virtual environment. Relative paths are
# resolved from the repository root.
set -euo pipefail
cd "$(dirname "$0")"

TEX=1; EXTRACT=0; SYSTEM_SITE_PACKAGES=0
for a in "$@"; do
  case "$a" in
    --no-tex) TEX=0 ;;
    --extract) EXTRACT=1 ;;
    --system-site-packages) SYSTEM_SITE_PACKAGES=1 ;;
    *) echo "unknown option: $a" >&2; exit 2 ;;
  esac
done
step() { printf '\n==> %s\n' "$*"; }

# 1. Python and Newclid.
VENV_DIR=${ZPD_VENV:-.venv-newclid}
SOLVER_PY="$VENV_DIR/bin/python"
step "Newclid venv ($VENV_DIR), Newclid repo in third_party/"
VENV_ARGS=()
if [ "$SYSTEM_SITE_PACKAGES" = 1 ]; then
  VENV_ARGS+=(--system-site-packages)
fi
ZPD_VENV="$VENV_DIR" bash ddar/setup_newclid.sh "${VENV_ARGS[@]}"

step "torch (CPU), geo-lm, pyarrow, pytest, matplotlib"
"$SOLVER_PY" -c "import torch" 2>/dev/null ||
  "$SOLVER_PY" -m pip install torch --index-url https://download.pytorch.org/whl/cpu
"$SOLVER_PY" -m pip install -q -e geo-lm pyarrow pytest matplotlib "transformers==4.52.4"  # transformers: pipeline/hf_tool.py (GenesisGeo, local LLMs)

# 2. Training data: the exact 100k GenesisGeo split is kept in git as .gz
#    (3.5 MB instead of a 1 GB download); unpack it next to the archives.
step "GenesisGeo train/val split (data/genesisgeo/)"
for f in train val; do
  if [ ! -s data/genesisgeo/$f.txt ]; then
    gunzip -kf data/genesisgeo/$f.txt.gz
  fi
done
wc -l data/genesisgeo/train.txt data/genesisgeo/val.txt

# 3. System packages.
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
PKGS=()
if [ "$TEX" = 1 ] && ! command -v latexmk >/dev/null; then
  PKGS+=(latexmk lmodern texlive-latex-base texlive-latex-recommended texlive-latex-extra
         texlive-fonts-recommended texlive-lang-european texlive-pictures texlive-xetex)
fi
if [ "$TEX" = 1 ]; then
  # The same build also exports the editable slides and the A0 poster.
  if ! dpkg-query -W -f='${db:Status-Abbrev}' libreoffice-impress 2>/dev/null | grep -q '^ii '; then
    PKGS+=(libreoffice-impress)
  fi
  command -v rsvg-convert >/dev/null || PKGS+=(librsvg2-bin)
  command -v pdfinfo >/dev/null || PKGS+=(poppler-utils)
  # Some TeX installations include the Lua engine but omit its font loader.
  if ! command -v lualatex >/dev/null || ! kpsewhich luaotfload-main.lua >/dev/null 2>&1; then
    PKGS+=(texlive-luatex)
  fi
  if ! dpkg-query -W -f='${db:Status-Abbrev}\n' 'fonts-liberation*' 2>/dev/null | grep -q '^ii '; then
    PKGS+=(fonts-liberation)
  fi
fi
if [ "$EXTRACT" = 1 ] && ! command -v pdftotext >/dev/null; then
  PKGS+=(poppler-utils antiword catdoc libreoffice-core libreoffice-writer)
fi
if [ ${#PKGS[@]} -gt 0 ]; then
  step "apt: ${PKGS[*]}"
  # The universal Codespace image ships a Yarn apt repo whose signing key has
  # expired; it makes `apt-get update` fail (exit 100). We don't need Yarn.
  if [ -f /etc/apt/sources.list.d/yarn.list ]; then
    $SUDO mv /etc/apt/sources.list.d/yarn.list /etc/apt/sources.list.d/yarn.list.disabled
  fi
  $SUDO apt-get update -qq
  DEBIAN_FRONTEND=noninteractive $SUDO apt-get install -y -qq --no-install-recommends "${PKGS[@]}"
fi

# 4. Check.
step "tests"
"$SOLVER_PY" -m pytest -q

printf '\nSetup done. Activate the environment with:\n  source %q\n' "$VENV_DIR/bin/activate"
printf '\nSee docs/README.md for usage.\n'
