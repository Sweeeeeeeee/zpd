import csv
import json

from bench.latvia import translation_status as status


def test_solve_cache_matches_configuration_and_budget(tmp_path):
    out = tmp_path / "solve.json"
    record = dict(hash="abc", config="full", time_s=60, solved=False, failure="time limit (60s)")
    out.write_text(json.dumps(record))
    assert status.cached_solve(out, "abc", "full", 60) == record
    assert status.cached_solve(out, "abc", "circles", 60) is None
    assert status.cached_solve(out, "abc", "full", 90) is None
    for changes in ({"solved": None}, {"failure": "worker crashed"}):
        out.write_text(json.dumps({**record, **changes}))
        assert status.cached_solve(out, "abc", "full", 60) is None


def test_filtered_status_preserves_other_records_and_decisions(tmp_path, monkeypatch):
    monkeypatch.setattr(status, "ROOT", tmp_path)
    monkeypatch.setattr(status, "GT", tmp_path)
    monkeypatch.setattr(status, "WORK", tmp_path / "_work")
    (tmp_path / "decisions.csv").write_text("id,reviewer,decision,reason\nb,owner,reject,duplicate\n")
    rows = [dict(id=k, rel=k, pilot="") for k in ("a", "b")]
    status.write_status(rows)
    status.write_status(rows[:1], partial=True)
    with (tmp_path / "status.csv").open() as stream:
        a, b = csv.DictReader(stream)
    assert a["id"] == "a" and b["id"] == "b"
    assert (b["stage"], b["decision"], b["reviewer"]) == ("rejected", "reject", "owner")


def test_sparse_translation_retries_twelve_seeds_and_requires_four_built(monkeypatch):
    from types import SimpleNamespace
    calls = []

    def simulate(argv, **kwargs):
        seeds = int(argv[-1])
        calls.append(seeds)
        built = 1 if seeds == 6 else 3
        text = "\n".join(f"seed {i}: min point distance 2  goal: ok" for i in range(built))
        return SimpleNamespace(stdout=text + f"\nOK    goal holds in all {built} drawings", returncode=0)

    monkeypatch.setattr(status.subprocess, "run", simulate)
    result = status.check_drawings("figure.txt")
    assert calls == [6, 12]
    assert result["built"] == 3 and not result["figure_ok"]
    assert not status.enough_drawings({"figure_ok": True, "figure": "OK    goal holds in all 1 drawings"})
    assert status.enough_drawings({"figure_ok": True, "figure": "OK    goal holds in all 4 drawings"})


def test_explicit_decision_requires_a_real_translation_and_preserves_prior_files(tmp_path, monkeypatch):
    import pytest

    monkeypatch.setattr(status, "ROOT", tmp_path)
    monkeypatch.setattr(status, "GT", tmp_path)
    monkeypatch.setattr(status, "WORK", tmp_path / "_work")
    rows = [dict(id=k, rel=k, pilot="") for k in ("one", "two")]
    work = tmp_path / "_work" / "A"
    work.mkdir(parents=True)
    (work / "one.txt").write_text("a b = segment a b ? cong a b a b\n")
    (work / "two.txt").write_text("# untranslatable: missing hypothesis\n")
    old = tmp_path / "one.txt"
    old.write_text("previous accepted text")
    decisions = tmp_path / "decisions.csv"
    for choice, expected in (("accept A", "without a construction"),
                             ("accept B", "without a construction"),
                             ("accept unknown", "unknown translation decision")):
        decisions.write_text(f"id,reviewer,decision,reason\none,owner,accept A,ok\ntwo,owner,{choice},reason\n")
        with pytest.raises(ValueError, match=expected):
            status.write_status(rows)
        assert old.read_text() == "previous accepted text"
        assert not (tmp_path / "status.csv").exists()
    decisions.write_text("id,reviewer,decision,reason\none,owner,accept A,ok\ntwo,owner,fix: source,reason\n")
    status.write_status(rows)
    assert old.read_bytes() == (work / "one.txt").read_bytes()
    with (tmp_path / "status.csv").open() as stream:
        assert [r["stage"] for r in csv.DictReader(stream)] == ["accepted", "review"]
    annotated = "# later source audit\n" + old.read_text()
    old.write_text(annotated)
    status.write_status(rows)
    assert old.read_text() == annotated
    decisions.write_text("id,reviewer,decision,reason\none,owner,reject: mismatch,checked\n")
    status.write_status(rows[:1], partial=True)
    assert not old.exists()
    archived, = (tmp_path / "_work/withdrawn").rglob("one.txt")
    assert archived.read_text() == annotated


def _review_fixture_row(root, start, row):
    status.ROOT = status.GT = root
    status.WORK = root / "_work"
    start.wait(timeout=15)
    status.write_status([row], partial=True)


def test_parallel_filtered_updates_keep_each_review_decision(tmp_path, monkeypatch):
    import multiprocessing

    monkeypatch.setattr(status, "ROOT", tmp_path)
    monkeypatch.setattr(status, "GT", tmp_path)
    monkeypatch.setattr(status, "WORK", tmp_path / "_work")
    rows = [dict(id=str(i), rel=str(i), pilot="") for i in range(6)]
    status.write_status(rows)
    (tmp_path / "decisions.csv").write_text("id,reviewer,decision,reason\n" + "".join(
        f"{r['id']},owner,reject: mismatch,reviewed\n" for r in rows))
    ctx = multiprocessing.get_context("spawn")
    start = ctx.Barrier(len(rows))

    children = [ctx.Process(target=_review_fixture_row, args=(tmp_path, start, r)) for r in rows]
    for child in children:
        child.start()
    for child in children:
        child.join(15)
        assert child.exitcode == 0
    with (tmp_path / "status.csv").open() as stream:
        assert {r["id"]: r["stage"] for r in csv.DictReader(stream)} == {
            r["id"]: "rejected" for r in rows}
