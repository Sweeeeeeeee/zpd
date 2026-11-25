#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "$0")/../preliminary"
mode=${1:-submission}
case "$mode" in
    submission)
        document=submission
        destination=submission.pdf
        poppler=pdffonts
        ;;
    preview)
        document=submission-preview
        destination=title-preview.pdf
        poppler=pdfseparate
        ;;
    *)
        printf '%s\n' 'Use submission or preview.' >&2
        exit 2
        ;;
esac
if ! command -v "$poppler" >/dev/null; then
    printf 'Install Poppler (%s) to build this PDF.\n' "$poppler" >&2
    exit 1
fi

umask 077
work=$(mktemp -d "${TMPDIR:-/tmp}/zpd-submission.XXXXXXXX")
staged=''
trap 'rm -rf -- "$work"; if [[ -n "$staged" ]]; then rm -f -- "$staged"; fi' EXIT

latexmk -lualatex -outdir="$work" -interaction=nonstopmode -halt-on-error "$document.tex"
artifact="$work/$document.pdf"
if [[ "$mode" == preview ]]; then
    pdfseparate -f 1 -l 1 "$artifact" "$work/title-%d.pdf"
    artifact="$work/title-1.pdf"
elif ! LC_ALL=C pdffonts -f 1 -l 2 "$artifact" | awk '
    NR > 2 && NF {
        name = $1
        if (substr(name, 1, 6) ~ /^[A-Z]+$/ && substr(name, 7, 1) == "+") name = substr(name, 8)
        seen = 1
        if (name !~ /^TimesNewRoman[[:alnum:]-]*$/ || $(NF - 4) != "yes") invalid = 1
    }
    END { exit !(seen && !invalid) }
'; then
    printf '%s\n' 'The title page and abstracts must embed Times New Roman.' >&2
    exit 1
fi

mkdir -p submission-build
staged=$(mktemp submission-build/.submission.XXXXXXXX)
cp -- "$artifact" "$staged"
mv -f -- "$staged" "submission-build/$destination"
printf 'Generated preliminary/submission-build/%s.\n' "$destination"
