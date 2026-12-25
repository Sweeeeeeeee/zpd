"""Prepare the published scanner and its model-free API for the mainServer ZPD service."""
import argparse
import gzip
import shutil
import tarfile
from pathlib import Path
from tempfile import NamedTemporaryFile

from bench.scanner_server import MATERIAL_ROUTES

ROOT = Path(__file__).resolve().parents[1]
# This distributable contains scanner source only. Historical data, personal
# title sheets, model weights and training code aren't needed by the hosted API.
MODULES = {
    "bench": ("__init__", "store", "scanner_server", "scanner_solver", "scanner_certificate",
              "scanner_replay", "scanner_auxiliary"),
    "bench/latvia": ("__init__", "ar_audit", "construction", "exact_coordinates", "finalize", "paired_ar", "proof_catalog",
                     "retry_merges", "scan", "scan_plan", "scanner_records", "translation_status"),
    "ddar": ("__init__", "engine", "runner", "incidence", "rule_config", "domains"),
    "pipeline": ("__init__", "search", "solve", "tools"),
}


def pack_solver(destination):
    files = [f"{folder}/{name}.py" for folder, modules in MODULES.items() for name in modules]
    files += ["pipeline/configs/domains/full.json"]
    files += [f"ddar/configs/domains/{name}.json" for name in ("full", "circles", "no_similarity")]
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=destination.parent, delete=False) as temp:
        path = Path(temp.name)
    try:
        with path.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w") as archive:
                for name in sorted(files):
                    source = ROOT / name
                    info = tarfile.TarInfo(name)
                    info.mode, info.size = 0o644, source.stat().st_size
                    with source.open("rb") as stream:
                        archive.addfile(info, stream)
        path.chmod(0o644)
        path.replace(destination)
    finally:
        path.unlink(missing_ok=True)


def export(service):
    if not (service / "compose.yml").is_file() or not (service / "solver/Dockerfile").is_file():
        raise ValueError("Norādi mainServer sites/zpd servisa mapi.")
    public = service / "site"
    public.mkdir(exist_ok=True)
    pages = ROOT / "docs/results"
    sources = {"index.html": pages / "index.html",
               **{route.lstrip("/"): artifact for route, artifact in MATERIAL_ROUTES.items()}}
    for path in (pages / "prezentacija").iterdir():
        if path.is_file() and not path.is_symlink() and path.suffix in (".html", ".js", ".css", ".jpg", ".png", ".svg", ".webp"):
            sources["prezentacija/" + path.name] = path
    if "prezentacija/index.html" not in sources:
        raise ValueError("Trūkst tiešsaistes prezentācijas.")
    for name, source in sources.items():
        dest = public / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        dest.chmod(0o644)
    pack_solver(service / "solver/scanner-source.tar.gz")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("service", type=Path)
    export(parser.parse_args().service)
