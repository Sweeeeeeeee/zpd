"""LU NMS olimpiāžu uzdevumu krājuma sagatavošana.

    python -m bench.latvia report    # parāda krājuma apjomu un pārbaudāmos ierakstus
    python -m bench.latvia fetch     # lejupielādē avota dokumentus (ap 240 MB)
    python -m bench.latvia build     # nolasa avotus un atjauno problems/latvia/

Avotu kešatmiņa pēc noklusējuma ir ~/.cache/zpd-nms. Citu vietu var norādīt ar
NMS_CACHE. PDF nolasīšanai vajag pdftotext, vecajiem Word failiem arī LibreOffice.
"""

from __future__ import annotations

import csv
import fcntl
import html
import json
import os
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

from bench.latvia.catalog import ARCHIVE_PAGES, COMPETITIONS, SITE, Instance, Source, classify, group
from bench.latvia.extract import file_text, normalize, pdf_text
from bench.latvia.split import Problem, merge, quality, split, split_tst
from bench.latvia.topics import geometry_kind

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "problems" / "latvia"
CACHE = Path(os.environ.get("NMS_CACHE", Path.home() / ".cache" / "zpd-nms"))
AGENT = "zpd-olympiad-archive/1.0 (research project; polite single-threaded download)"


def _local_name(url: str) -> str:
    path = urllib.parse.unquote(url.split("nms.lu.lv/", 1)[-1])
    for prefix, short in (("Arhivs/Olimpiades/", ""), ("Arhivs/IMO/", "INTL/"),
                          ("baltic_way_2013/BW_problems_solutions/", "INTL/")):
        if prefix in path:
            return short + path.split(prefix, 1)[1]
    return "OTHER/" + path.rsplit("/", 1)[-1]


def archive_urls() -> dict[str, str]:
    """Every file linked from the archive pages, with the school year it is listed under ("" if none)."""
    urls: dict[str, str] = {}
    for page in ARCHIVE_PAGES:
        req = urllib.request.Request(page, headers={"User-Agent": AGENT})
        text = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
        season = ""
        for m in re.finditer(r'(\d{4})\./\s*(\d{4})\.|href="(/fileadmin/[^"]+)"', text):
            if m.group(1):
                season = f"{m.group(1)}/{m.group(2)[2:]}"
            else:
                urls.setdefault(SITE + html.unescape(m.group(3)), season if page == ARCHIVE_PAGES[0] else "")
    return dict(sorted(urls.items()))


def fetch() -> None:
    urls = archive_urls()
    (CACHE / "raw").mkdir(parents=True, exist_ok=True)
    (CACHE / "urls.txt").write_text("".join(f"{u}\t{s}\n" for u, s in urls.items()))
    for i, url in enumerate(urls, 1):
        target = CACHE / "raw" / _local_name(url)
        if target.exists() and target.stat().st_size:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(urllib.parse.quote(url, safe=":/%"), headers={"User-Agent": AGENT})
        try:
            target.write_bytes(urllib.request.urlopen(req, timeout=120).read())
        except Exception as e:  # keep going; report at the end
            print(f"Neizdevās lejupielādēt {url} ({e})", file=sys.stderr)
        time.sleep(0.2)
        if i % 50 == 0:
            print(f"{i}/{len(urls)}")
    print(f"Arhīvā atrastas {len(urls)} saites. Avotu mape: {CACHE / 'raw'}")


def _text(source: Source) -> str:
    cached = CACHE / "text" / (source.file + ".txt")
    if cached.exists():
        return cached.read_text()
    text = file_text(CACHE / "raw" / source.file, docx_dir=CACHE / "docx" / Path(source.file).parent)
    cached.parent.mkdir(parents=True, exist_ok=True)
    cached.write_text(text)
    return text


def sources() -> list[Source]:
    out = []
    for line in (CACHE / "urls.txt").read_text().splitlines():
        url, _, season = line.partition("\t")
        s = classify(_local_name(url), url, season or None)
        if s is not None and (CACHE / "raw" / s.file).exists():
            out.append(s)
    return out


_ADJACENT_GRADES = re.compile(r"(?mi)^\s*\d{1,2}\.\s*klase\s*\n\s*\d{1,2}\.\s*klase\s*$")


def _split_source(source, instance):
    text = _text(source)
    combined = source.role == "combined"
    if instance.competition == "tst":
        return split_tst(text, combined=combined)
    problems = split(text, olympiad=instance.number, combined=combined)
    # Some two-column PDFs give both grade headers before either set of
    # problems. Poppler's content-stream order can recover the two columns.
    if source.file.lower().endswith(".pdf") and _ADJACENT_GRADES.search(text):
        raw = pdf_text(CACHE / "raw" / source.file, raw=True)
        alternate = split(normalize(raw), olympiad=instance.number, combined=combined)

        def keys(rows):
            return {(p.grade, p.day, p.number) for p in rows}

        if keys(problems) < keys(alternate):
            return alternate
    return problems


def _read(inst: Instance) -> tuple[list[Problem], Source | None, float]:
    """Parse every problem-bearing source of an instance; keep the best reading.

    The reading with the most problems sets the problem list, and each
    statement is then taken from whichever file (.doc/.docx/.pdf) renders it best.
    """
    lv = any(o.lang == "lv" for o in inst.sources)
    scored = []
    for s in inst.sources:
        if s.role == "solutions" or (s.lang != "lv" and lv):
            continue
        problems = _split_source(s, inst)
        scored.append((quality(problems) + (0.5 if s.role == "problems" else 0), len(problems), s, problems))
    if not scored:
        return [], None, 0.0
    # most problems first (a reading that misses a grade header loses problems), then readability
    scored.sort(key=lambda t: (-t[1], -t[0]))
    q, n, src, problems = scored[0]
    if q <= 0:
        return [], None, 0.0
    others = [t[3] for t in scored[1:] if t[2].role == src.role]
    return merge([problems] + others), src, q


def _slug(p: Problem, inst: Instance) -> str:
    parts = []
    if p.day == 9:
        parts.append("extra")
    elif p.day and (p.day > 1 or inst.competition == "tst"):
        parts.append(f"day{p.day}")
    if p.grade:
        parts.append("grade" + "-".join(f"{int(g):02d}" for g in p.grade.split("-")))
    return "/".join(parts + [f"p{p.number}"])


def _front_matter(meta: dict) -> str:
    lines = ["---"]
    for k, v in meta.items():
        if isinstance(v, list):
            v = "[" + ", ".join(v) + "]"
        elif v is None:
            v = ""
        elif isinstance(v, str) and k in ("problem", "grade", "season", "title"):
            v = '"' + v.replace('"', "'") + '"'   # keep "26.3" and "8-9" strings in YAML
        lines.append(f"{k}: {v}")
    return "\n".join(lines + ["---", ""])


def needs_review(text: str) -> list[str]:
    """Reasons a statement may not be complete: lost formulas or pictures, very short text, odd characters."""
    why = []
    if "[formula]" in text:
        why.append("formula missing")
    if "[attēls]" in text or re.search(r"\b(zīm|att)\.", text):
        why.append("has a figure")
    if len(text) < 60:
        why.append("very short")
    lines = [l for l in text.split("\n") if l.strip()]
    if lines and sum(len(l.strip()) <= 3 for l in lines) > max(3, len(lines) // 4):
        why.append("broken formula layout")
    return why


OVERRIDES = OUT / "geometry_overrides.csv"


def _overrides() -> dict[str, str]:
    """Hand corrections of the geometry tag: id,geometry (plane | solid | no) per line."""
    if not OVERRIDES.exists():
        return {}
    with open(OVERRIDES) as f:
        return {r["id"]: r["geometry"] for r in csv.DictReader(f) if r.get("id")}


def _write_catalogue(stage: Path, source_files: list[Source]) -> list[dict]:
    insts = group(source_files)
    # Selection tests: per-day problem files beat the combined problems+solutions file, unless unreadable.
    readings: dict[int, tuple] = {id(i): _read(i) for i in insts}
    for i in insts:
        if i.competition == "tst" and "/" not in i.part:
            days = [d for d in insts if d.competition == "tst" and d.year == i.year and d.part.startswith(i.part + "/")]
            day_ok = [d for d in days if readings[id(d)][2] >= 2]
            if day_ok:
                readings[id(i)] = ([], None, 0.0)
                for d in day_ok:
                    d.sources.extend(s for s in i.sources if s.role != "problems")
            else:
                for d in days:
                    readings[id(d)] = ([], None, 0.0)
                    i.sources.extend(d.sources)

    for sub in ("all", "geometry"):
        (stage / sub).mkdir()
    overrides = _overrides()
    rows = []
    for inst in insts:
        problems, src, _ = readings[id(inst)]
        if not problems:
            continue
        solutions = [s.url for s in inst.sources if s.role in ("solutions", "combined")]
        originals = [s.url for s in inst.sources if s.role in ("problems", "combined")]
        kind = inst.part.partition("/")[0] if inst.competition == "tst" else ""
        base = f"{inst.competition}/{inst.year}_{kind}" if kind else f"{inst.competition}/{inst.key}"
        for p in problems:
            rel = f"{base}/{_slug(p, inst)}"
            geo, keys = geometry_kind(p.text)
            if f"latvia/{rel}" in overrides:
                geo = {"no": ""}.get(overrides[f"latvia/{rel}"], overrides[f"latvia/{rel}"])
                keys = ["(set by hand)"]
            review = needs_review(p.text)
            day = "extra" if p.day == 9 else p.day or (2 if inst.part.endswith("day2") else None)
            title = COMPETITIONS[inst.competition]
            if inst.number:
                title = title.replace("Latvijas", f"Latvijas {inst.number}.", 1)
            if kind:
                title += f" — {'Baltijas ceļa' if kind == 'bw' else 'IMO'} atlase"
            meta = {
                "id": f"latvia/{rel}",
                "competition": inst.competition,
                "title": title,
                "olympiad": inst.number,
                "year": inst.year,
                "season": inst.season,
                "day": day,
                "grade": p.grade,
                "problem": p.label,
                "geometry": geo or "no",
                "geometry_keywords": keys[:8],
                "needs_review": review,
                "source": src.url,
                "originals": originals,
                "solutions": solutions,
            }
            body = _front_matter(meta) + "\n" + p.text.strip() + "\n"
            path = stage / "all" / (rel + ".md")
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8") as stream:
                stream.write(body)
            if geo:
                link = stage / "geometry" / (rel + ".md")
                link.parent.mkdir(parents=True, exist_ok=True)
                link.symlink_to(os.path.relpath(path, link.parent))
            rows.append({"id": meta["id"], "path": f"all/{rel}.md", "competition": inst.competition,
                         "olympiad": inst.number or "", "year": inst.year, "season": inst.season,
                         "day": day or "", "grade": p.grade or "", "problem": p.label, "geometry": geo or "no",
                         "chars": len(p.text), "needs_review": "; ".join(review), "source": src.url})
    if not rows:
        raise ValueError("No problems extracted. Check the source cache before rebuilding the catalogue.")
    with (stage / "index.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return rows


CATALOGUE_PARTS = ("all", "geometry", "index.csv")


def _finish_or_recover(work: Path, output: Path) -> None:
    """A marker survives interrupted replacements. Without it the new edition is complete or unpublished."""
    if not work.exists():
        return
    marker = work / "replacing.json"
    if marker.is_file():
        original_parts = json.loads(marker.read_text())
        for name in CATALOGUE_PARTS:
            saved = work / "previous" / name
            live = output / name
            if saved.exists():
                if live.exists():
                    live.replace(work / ("discard-" + name))
                saved.replace(live)
            elif name not in original_parts and live.exists():
                live.replace(work / ("discard-" + name))
        marker.unlink()
    shutil.rmtree(work)


def build() -> list[dict]:
    """Build beside the live catalogue. Keep old paths readable after errors and recover an interrupted swap."""
    OUT.mkdir(parents=True, exist_ok=True)
    directory = os.open(OUT, os.O_RDONLY | os.O_DIRECTORY)
    work = OUT / ".catalogue-rebuild"
    try:
        # Lock the directory itself; removing a lock file can let two importers lock different inodes.
        fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
        _finish_or_recover(work, OUT)
        stage = work / "new"
        stage.mkdir(parents=True)
        try:
            available = sources()
            earlier_problems: dict[str, set[str]] = {}
            if (OUT / "index.csv").is_file():
                with (OUT / "index.csv").open(encoding="utf-8", newline="") as stream:
                    for row in csv.DictReader(stream):
                        earlier_problems.setdefault(row["source"], set()).add(row["id"])
                if not available and earlier_problems:
                    raise ValueError("Previously indexed source files are missing from the cache")
            rows = _write_catalogue(stage, available)
            rebuilt_ids = {row["id"] for row in rows}
            cached_sources = {source.url for source in available}
            for url, problem_ids in earlier_problems.items():
                # An alternative edition may supply the same problems if the earlier source is absent.
                missing = problem_ids - rebuilt_ids
                if missing:
                    reason = ("Source is missing from the cache" if url not in cached_sources
                              else "Not all previously indexed problems were extracted")
                    raise ValueError(f"{reason}: {url}. Missing IDs: {', '.join(sorted(missing))}")
            previous = work / "previous"
            previous.mkdir()
            existing = [name for name in CATALOGUE_PARTS if (OUT / name).exists()]
            marker = work / "replacing.json"
            pending = marker.with_suffix(".tmp")
            pending.write_text(json.dumps(existing), encoding="utf-8")
            pending.replace(marker)
            for name in CATALOGUE_PARTS:
                if name in existing:
                    (OUT / name).replace(previous / name)
                (stage / name).replace(OUT / name)
            marker.unlink()
        finally:
            _finish_or_recover(work, OUT)
        return rows
    finally:
        os.close(directory)


def report(rows: list[dict] | None = None) -> None:
    if rows is None:
        with open(OUT / "index.csv") as f:
            rows = list(csv.DictReader(f))
    per = Counter((r["competition"], r["season"], r["olympiad"]) for r in rows)
    geo = Counter(r["geometry"] for r in rows)
    comp = Counter(r["competition"] for r in rows)
    print(f"Uzdevumu skaits: {len(rows)}. Planimetrija: {geo['plane']}. Stereometrija: {geo['solid']}.")
    for c, n in sorted(comp.items()):
        editions = sum(1 for k in per if k[0] == c)
        print(f"  {COMPETITIONS.get(c, c)}. Uzdevumu skaits: {n}. Izdevumu skaits: {editions}.")
    grades = Counter((r["competition"], r["season"], r["olympiad"], r["day"], r["grade"]) for r in rows)
    odd = [(k, n) for k, n in grades.items() if k[4] and not 3 <= n <= 7]
    for k, n in sorted(odd):
        print("  Neparasts uzdevumu skaits:", k, n)
    tiny = [r for r in rows if int(r["chars"]) < 40]
    for r in tiny:
        print("  Īss uzdevuma teksts:", r["id"])


def main(argv: list[str]) -> None:
    cmd = argv[0] if argv else "build"
    if cmd == "fetch":
        fetch()
    elif cmd == "build":
        report(build())
    elif cmd == "report":
        report()
    else:
        print(__doc__)

