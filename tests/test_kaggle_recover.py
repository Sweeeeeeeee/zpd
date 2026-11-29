import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import pytest

path = Path(__file__).resolve().parents[1] / "kaggle/recover_job.py"
spec = importlib.util.spec_from_file_location("zpd_recover_job", path)
recovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recovery)


def test_versioned_receipt_and_rejects_slugs_with_url_components(tmp_path):
    receipt = tmp_path / "jobs.json"
    receipt.write_text(json.dumps({"job": "owner/notebook", "version": 2, "archive": recovery.ARCHIVE}))
    assert recovery.job_reference(None, None, receipt) == ("owner", "notebook", 2)
    request = recovery.bind(SimpleNamespace(), recovery.job_reference(None, None, receipt))
    assert (request.user_name, request.kernel_slug, request.version_label) == ("owner", "notebook", "v2")
    for invalid in ("https://kaggle.com/code/owner/notebook", "owner/..", "owner/x?secret"):
        with pytest.raises(recovery.RecoveryError):
            recovery.job_reference(invalid, None, receipt)
    receipt.write_text(json.dumps({"job": "owner/notebook"}))
    with pytest.raises(recovery.RecoveryError, match="exact notebook version"):
        recovery.job_reference(None, None, receipt)


def test_authenticated_transport_rejects_redirect_and_foreign_host():
    calls = []
    response = SimpleNamespace(status_code=302, close=lambda: calls.append("closed"))
    session = SimpleNamespace(trust_env=True, send=lambda request, **kwargs: (calls.append(kwargs), response)[1])
    recovery.prevent_redirects(session)
    with pytest.raises(recovery.RecoveryError, match="unexpected authentication endpoint"):
        session.send(SimpleNamespace(url="https://api.kaggle.com.attacker.example/"))
    assert calls == []
    with pytest.raises(recovery.RecoveryError, match="redirected"):
        session.send(SimpleNamespace(url="https://api.kaggle.com/v1/get"), allow_redirects=True)
    assert calls == [{"allow_redirects": False, "timeout": (10, 45), "verify": True}, "closed"]
    assert session.trust_env is False


def test_paged_listing_ignores_unexpected_output_names():
    archive = "https://storage.googleapis.com/bench?signature=fixture"
    pages = [
        SimpleNamespace(files=[SimpleNamespace(file_name="shadow/" + recovery.ARCHIVE, url="bad")],
                        next_page_token="next"),
        SimpleNamespace(files=[SimpleNamespace(file_name=recovery.ARCHIVE, url=archive)], next_page_token=""),
    ]
    service = SimpleNamespace(list_kernel_session_output=lambda request: pages.pop(0))
    request = SimpleNamespace(page_token="")
    assert recovery.archive_url(service, request) == archive
    assert request.page_token == "next"


@pytest.fixture
def benchmark_output():
    plan = json.loads((recovery.ROOT / "kaggle/cloud_benchmark_plan.json").read_text())
    problems = [f"case-{index}" for index in range(plan["expected_problem_ids"])]
    measured = {"solved": False, "proof": None, "failure_reason": "time limit (60s)"}
    manifest = {"plan": plan, "status": "time_limit_paused", "completed_domains": [],
                "measured_cells": {"deduction": 1, "mid": 0, "smollm2_135m": 0}}
    report = {"inputs": {"domain": "circles", "problem_ids": problems},
              "rows": {json.dumps([problems[0], "ddar"]): measured}}
    return manifest, report


def write_benchmark(archive_path, manifest, report=None):
    with ZipFile(archive_path, "w") as archive:
        archive.writestr("zpd-results-cuda/benchmark-manifest.json", manifest)
        if report is not None:
            archive.writestr("zpd-results-cuda/comparison/circles.partial.json", json.dumps(report))


def test_known_archive_layout_and_extra_member_rejection(tmp_path, benchmark_output):
    archive_path = tmp_path / recovery.ARCHIVE
    manifest, report = benchmark_output
    write_benchmark(archive_path, json.dumps(manifest), report)
    recovery.validate_archive(archive_path)
    with ZipFile(archive_path, "a") as archive:
        archive.writestr("zpd-results-cuda/../../unexpected", "{}")
    with pytest.raises(recovery.RecoveryError, match="output layout"):
        recovery.validate_archive(archive_path)


def test_external_pilot_archive_requires_its_plan_and_exact_case_ids(tmp_path):
    plan = json.loads(recovery.PILOT_PLAN.read_text())
    archive_path = tmp_path / recovery.ARCHIVE
    manifest = {"plan": plan, "status": "time_limit_paused", "completed_domains": [],
                "measured_cells": {"deduction": 1, **dict.fromkeys(plan["proposers"], 0)}}
    problems = plan["problem_ids"].copy()
    report = {"inputs": {"domain": "circles", "problem_ids": problems},
              "rows": {json.dumps([problems[0], "ddar"]):
                       {"solved": False, "proof": None, "failure_reason": "time limit (60s)"}}}
    write_benchmark(archive_path, json.dumps(manifest), report)
    recovery.validate_archive(archive_path, recovery.PILOT_PLAN)
    with pytest.raises(recovery.RecoveryError):
        recovery.validate_archive(archive_path)
    problems[-1] = "foreign-case-with-same-count"
    write_benchmark(archive_path, json.dumps(manifest), report)
    with pytest.raises(recovery.RecoveryError):
        recovery.validate_archive(archive_path, recovery.PILOT_PLAN)


@pytest.mark.parametrize("defect", ["damaged_manifest", "incorrect_count", "no_measurements", "bad_crc"])
def test_rejects_benchmark_without_verified_measurements(tmp_path, benchmark_output, defect):
    archive_path = tmp_path / recovery.ARCHIVE
    manifest, report = benchmark_output
    if defect == "incorrect_count":
        manifest["measured_cells"]["deduction"] = 2
    elif defect == "no_measurements":
        manifest["measured_cells"]["deduction"] = 0
        report = None
    manifest_text = "plain damaged text" if defect == "damaged_manifest" else json.dumps(manifest)
    write_benchmark(archive_path, manifest_text, report)
    if defect == "bad_crc":
        raw_zip = archive_path.read_bytes()
        archive_path.write_bytes(raw_zip.replace(b"time limit (60s)", b"time limit (61s)"))
    with pytest.raises(recovery.RecoveryError, match="invalid JSON or inconsistent measurement counts"):
        recovery.validate_archive(archive_path)


def test_complete_domain_matches_all_eligible_rows(tmp_path, benchmark_output):
    archive_path = tmp_path / recovery.ARCHIVE
    manifest, report = benchmark_output
    problems = report["inputs"]["problem_ids"]
    manifest["completed_domains"] = ["circles"]
    manifest["measured_cells"]["deduction"] = len(problems)
    report["measurements"] = [
        {"name": case, "policy": "ddar", "solved": True, "proof": "proof", "failure_reason": None}
        for case in problems
    ]
    with ZipFile(archive_path, "w") as archive:
        archive.writestr("zpd-results-cuda/benchmark-manifest.json", json.dumps(manifest))
        archive.writestr("zpd-results-cuda/comparison/circles.json", json.dumps(report))
    recovery.validate_archive(archive_path)


def test_download_only_publishes_valid_signed_output(tmp_path, benchmark_output, monkeypatch):
    import requests

    source = tmp_path / "fixture.zip"
    destination = tmp_path / "outputs" / recovery.ARCHIVE
    manifest, report = benchmark_output
    write_benchmark(source, json.dumps(manifest), report)
    location = "https://storage.googleapis.com/benchmark.zip?signature=fixture"
    blob = source.read_bytes()

    class FakeResponse:
        status_code = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def iter_content(self, chunk_size):
            yield blob

    class FakeSession:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def get(self, url, *, stream, allow_redirects, timeout):
            assert url == location
            assert not self.trust_env and not allow_redirects and stream
            return FakeResponse()

    monkeypatch.setattr(requests, "Session", FakeSession)
    with pytest.raises(recovery.RecoveryError, match="unexpected archive download endpoint"):
        recovery.download("https://storage.googleapis.com.untrusted.example/benchmark.zip", destination)
    assert not destination.exists()
    raw, blob = blob, b"invalid zip"
    with pytest.raises(recovery.BadZipFile):
        recovery.download(location, destination)
    assert not list(destination.parent.iterdir())
    blob = raw
    assert recovery.download(location, destination) == "saved"
    assert destination.read_bytes() == raw
    assert recovery.download(location, destination) == "already_saved"


def test_cpu_ag1_archive_keeps_device_and_problem_identity(tmp_path):
    plan_path = recovery.ROOT / "kaggle/cloud_ag1_pilot_plan.json"
    plan = json.loads(plan_path.read_text())
    name = plan["problem_ids"][0]
    receipt = tmp_path / "receipt.json"
    receipt.write_text(json.dumps({"job": "owner/cpu-study", "version": 3, "archive": plan["archive"]}))
    assert recovery.job_reference(None, None, receipt, plan["archive"]) == ("owner", "cpu-study", 3)
    with pytest.raises(recovery.RecoveryError):
        recovery.job_reference(None, None, receipt)

    manifest = {"plan": plan, "status": "time_limit_paused", "completed_domains": [],
                "measured_cells": {"deduction": 1, "ag1": 1}}
    measured = {"solved": False, "proof": None, "failure_reason": "time limit (60s)"}
    report = {"inputs": {"domain": "full", "problem_ids": plan["problem_ids"]},
              "rows": {json.dumps([name, policy]): measured for policy in ("ddar", "ag1")}}
    archive_path = tmp_path / plan["archive"]
    with ZipFile(archive_path, "w") as archive:
        archive.writestr("zpd-results-cpu/benchmark-manifest.json", json.dumps(manifest))
        archive.writestr("zpd-results-cpu/comparison/full.partial.json", json.dumps(report))
    recovery.validate_archive(archive_path, plan_path)
    with pytest.raises(recovery.RecoveryError):
        recovery.validate_archive(archive_path, recovery.PILOT_PLAN)


def test_hosted_ag1_verifier_requires_both_model_assets():
    from bench.verify_hosted_comparison import ROOT, load, validate_report

    plan = load(ROOT / "kaggle/cloud_ag1_pilot_plan.json")
    report = load(ROOT / "results/compare-cloud/ag1-cpu/full.json")
    del report["inputs"]["file_sha256"]["models/ag1/ag_ckpt_vocab/geometry.757.model"]
    with pytest.raises(ValueError, match="required model asset"):
        validate_report(plan, "ag1-cpu", "full", report, False)


def test_checkout_only_verifier_detects_a_raw_member_change(tmp_path):
    from shutil import copyfile
    from bench.verify_hosted_comparison import ROOT, verify

    for path in (ROOT / "results/compare-cloud/ag1-cpu").glob("*.json"):
        copyfile(path, tmp_path / path.name)
    verify("ag1-cpu", None, tmp_path, False, published_only=True)
    raw = tmp_path / "circles.json"
    raw.write_bytes(raw.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="Verified summary"):
        verify("ag1-cpu", None, tmp_path, False, published_only=True)
