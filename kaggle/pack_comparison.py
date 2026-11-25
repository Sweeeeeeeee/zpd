"""Build and verify an allowlisted snapshot of the Kaggle benchmark inputs."""
import argparse
import gzip
import hashlib
import io
import json
import os
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "zpd-kaggle-comparison"
MANIFEST = f"{PREFIX}/SHA256.json"
EXACT = (
    "kaggle/README.md", "kaggle/compare.sh", "kaggle/setup_benchmark.sh", "kaggle/pack_comparison.py",
    "data/genesisgeo/train.txt.gz", "models/registry.json", "geo-lm/pyproject.toml",
    "geo-lm/runs/mini/best.pt", "geo-lm/runs/mini_long/best.pt", "geo-lm/runs/mid/best.pt",
    "bench/__init__.py", "bench/store.py", "bench/compare_configs.py", "bench/compare_problems.txt",
    "bench/dataset.py", "bench/measurement_cache.py", "bench/latvia/__init__.py", "bench/latvia/scan.py",
    "bench/latvia/scan_plan.py", "bench/latvia/translation_status.py",
)
PATTERNS = (
    "kaggle/zpd_accel/*.py", "pipeline/*.py", "pipeline/configs/compare/*/*.json",
    "ddar/*.py", "ddar/configs/domains/*.json", "geo-lm/geo_lm/*.py",
)


def sha256(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest()


def files():
    selected = {ROOT / name for name in EXACT}
    for pattern in PATTERNS:
        matches = set(ROOT.glob(pattern))
        if not matches:
            raise ValueError(f"No files for required bundle pattern {pattern}")
        selected.update(matches)
    for path in sorted(selected):
        if not path.is_file() or path.resolve(strict=True) != path or not path.stat().st_size:
            # The package initializers in this repository can be empty.
            if path.name == "__init__.py" and path.is_file() and path.resolve(strict=True) == path:
                yield path.relative_to(ROOT).as_posix(), path
                continue
            raise ValueError(f"Missing, empty, or redirected bundle source {path}")
        yield path.relative_to(ROOT).as_posix(), path


def header(name, size, mode):
    info = tarfile.TarInfo(name)
    info.size = size
    info.mode = mode
    return info


def write_archive(stream):
    with gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0, compresslevel=1) as compressed:
        with tarfile.open(fileobj=compressed, mode="w|") as archive:
            checksums = {}
            for name, path in files():
                with path.open("rb") as source:
                    checksums[name] = sha256(source)
                    source.seek(0)
                    flags = 0o755 if path.suffix == ".sh" else 0o644
                    archive.addfile(header(f"{PREFIX}/{name}", path.stat().st_size, flags), source)
            manifest = (json.dumps(checksums, indent=2) + "\n").encode()
            archive.addfile(header(MANIFEST, len(manifest), 0o644), io.BytesIO(manifest))


def verify(path):
    hashes = {}
    expected = None
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            name = PurePosixPath(member.name)
            if not member.isfile() or len(name.parts) < 2 or name.parts[0] != PREFIX or ".." in name.parts:
                raise ValueError(f"Unexpected archive member {member.name}")
            relative = name.relative_to(PREFIX).as_posix()
            with archive.extractfile(member) as stream:
                if member.name == MANIFEST and expected is None:
                    expected = json.load(stream)
                elif relative not in hashes and member.name != MANIFEST:
                    hashes[relative] = sha256(stream)
                else:
                    raise ValueError(f"Duplicate archive member {member.name}")
    if hashes != expected or set(hashes) != {name for name, _ in files()}:
        raise ValueError("Archive membership or content differs from the checksums and file allowlist")
    with path.open("rb") as stream:
        return sha256(stream)


def build(output):
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(f"Bundle already exists at {output}")
    with tempfile.NamedTemporaryFile(dir=output.parent, prefix="zpd-kaggle-", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            write_archive(stream)
            stream.close()
            digest = verify(temporary)
            os.link(temporary, output)
        finally:
            temporary.unlink(missing_ok=True)
    return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    try:
        digest = verify(args.archive) if args.verify else build(args.archive)
    except (OSError, ValueError, tarfile.TarError) as exc:
        parser.error(str(exc))
    print(f"{digest}  {args.archive}")


if __name__ == "__main__":
    main()
