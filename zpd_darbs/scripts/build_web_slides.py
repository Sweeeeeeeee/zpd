"""Render the published presentation PDFs for browsers without a PDF viewer."""

from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / "docs/results/prezentacija"


def build():
    with TemporaryDirectory() as work:
        for language in ("lv", "en"):
            pdf = ROOT / f"zpd_darbs/prezentacija/zpd-aizstavesana-{language}.pdf"
            prefix = Path(work) / language
            subprocess.run(["pdftoppm", "-scale-to", "1600", "-png", pdf, prefix], check=True)
            pages = sorted(prefix.parent.glob(f"{language}-*.png"))
            if len(pages) != 8:
                raise ValueError(f"{pdf.name}: expected eight slides")
            for index, page in enumerate(pages, 1):
                with Image.open(page) as img:
                    img.save(TARGET / f"{language}-{index}.webp", quality=94, method=5)


if __name__ == "__main__":
    build()
