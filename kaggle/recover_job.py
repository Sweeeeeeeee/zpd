"""Read a hosted Kaggle benchmark status and optionally save its known output."""

import argparse
import json
import os
import re
import stat
import sys
import tempfile
from collections import Counter
from contextlib import contextmanager
from importlib.metadata import version
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]
SDK_VERSION = "0.1.38"
ARCHIVE = "zpd-results-cuda.zip"
PLAN = ROOT / "kaggle/cloud_benchmark_plan.json"
PILOT_PLAN = ROOT / "kaggle/cloud_external_pilot_plan.json"
API_HOST = "api.kaggle.com"
MAX_BYTES = 64 * 1024 * 1024
STATES = {"QUEUED", "RUNNING", "COMPLETE", "ERROR", "CANCEL_REQUESTED", "CANCEL_ACKNOWLEDGED", "NEW_SCRIPT"}


class RecoveryError(Exception):
    pass


def job_reference(slug, job_version, receipt, archive_name=ARCHIVE):
    if slug is None:
        if not receipt.is_file():
            raise RecoveryError(f"Supply an owner/notebook slug or the ignored .kaggle/{receipt.name} receipt.")
        saved = json.loads(receipt.read_text())
        if not isinstance(saved, dict) or saved.get("archive", archive_name) != archive_name:
            raise RecoveryError("The receipt does not identify the benchmark archive.")
        slug = saved.get("job")
        if job_version is None:
            job_version = saved.get("version")
        if job_version is None:
            raise RecoveryError("The ignored jobs receipt must identify an exact notebook version.")
    if not isinstance(slug, str) or not re.fullmatch(r"[a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+", slug):
        raise RecoveryError("Expected a Kaggle notebook reference in owner/notebook form.")
    if job_version is not None and (type(job_version) is not int or job_version <= 0):
        raise RecoveryError("Expected a positive notebook version.")
    return (*slug.split("/"), job_version)


def safe_host(url, allowed):
    uri = urlsplit(url)
    return (uri.scheme == "https" and uri.username is None and uri.password is None
            and uri.port in (None, 443) and not uri.fragment and bool(uri.hostname)
            and allowed(uri.hostname))


def prevent_redirects(session):
    session.trust_env = False
    send = session.send

    def guarded(request, **kwargs):
        if not safe_host(request.url, lambda host: host == API_HOST):
            raise RecoveryError("The SDK selected an unexpected authentication endpoint.")
        kwargs.update(allow_redirects=False, timeout=(10, 45), verify=True)
        response = send(request, **kwargs)
        if 300 <= response.status_code < 400:
            response.close()
            raise RecoveryError("The authenticated Kaggle endpoint redirected the request.")
        return response

    session.send = guarded


@contextmanager
def kaggle_service(token):
    if version("kagglesdk") != SDK_VERSION:
        raise RecoveryError("Install the pinned Kaggle SDK release before recovery.")
    from kagglesdk import KaggleClient, KaggleEnv

    with KaggleClient(env=KaggleEnv.PROD, api_token=token, verbose=False) as client:
        # The pinned SDK otherwise follows redirects in its requests Session.
        prevent_redirects(client.http_client()._session)
        yield client.kernels.kernels_api_client


def bind(request, job):
    request.user_name, request.kernel_slug, job_version = job
    if job_version is not None:
        request.version_label = f"v{job_version}"
    return request


def archive_url(service, request, archive_name=ARCHIVE):
    request.page_size = 100
    seen = set()
    while True:
        response = service.list_kernel_session_output(request)
        matches = [item.url for item in response.files or [] if item and item.file_name == archive_name]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise RecoveryError("Kaggle listed more than one matching benchmark archive.")
        if not response.next_page_token:
            raise RecoveryError("The completed version did not publish the benchmark archive.")
        if response.next_page_token in seen:
            raise RecoveryError("Kaggle repeated an output listing page.")
        seen.add(response.next_page_token)
        request.page_token = response.next_page_token


def validate_archive(path, plan_path=PLAN):
    plan = json.loads(plan_path.read_text())
    device = plan["device"]
    if device not in {"cpu", "cuda"} or plan["archive"] != f"zpd-results-{device}.zip":
        raise RecoveryError("Unexpected benchmark device or archive name.")
    root = f"zpd-results-{device}/"
    manifest = root + "benchmark-manifest.json"
    allowed = {manifest}
    for domain in ("full", "circles", "no_similarity"):
        for suffix in (".json", ".partial.json"):
            allowed.add(f"{root}comparison/{domain}{suffix}")
    with ZipFile(path) as archive:
        files = archive.infolist()
        names = {item.filename for item in files}
        if (len(names) != len(files) or not names <= allowed or manifest not in names
                or any(stat.S_IFMT(item.external_attr >> 16) not in (0, stat.S_IFREG) for item in files)
                or sum(item.file_size for item in files) > 2 * MAX_BYTES):
            raise RecoveryError("The downloaded ZIP does not match the benchmark output layout.")
        try:
            # Read every permitted member so ZipFile verifies its CRC.
            documents = {name: json.loads(archive.read(name)) for name in names}
            validate_counts(documents.pop(manifest), documents, root, plan)
        except (BadZipFile, TypeError, ValueError, KeyError, AttributeError):
            raise RecoveryError("The benchmark ZIP has invalid JSON or inconsistent measurement counts.") from None


def validate_counts(manifest, files, root, plan):
    if manifest["plan"] != plan:
        raise ValueError("Unexpected benchmark plan")
    domains, baseline, proposers = plan["domains"], plan["baseline"], plan["proposers"]
    counts = Counter({policy: 0 for policy in (baseline, *proposers)})
    complete_domains = []
    for domain in domains:
        complete_file = f"{root}comparison/{domain}.json"
        partial_file = f"{root}comparison/{domain}.partial.json"
        if complete_file in files and partial_file in files:
            raise ValueError("Both completed and partial domain reports are present")
        if complete_file in files:
            report = files[complete_file]
            complete_domains.append(domain)
            rows = [((row["name"], row["policy"]), row) for row in report["measurements"]]
        elif partial_file in files:
            report = files[partial_file]
            rows = [(tuple(json.loads(key)), row) for key, row in report["rows"].items()]
        else:
            continue
        problem_ids = report["inputs"]["problem_ids"]
        problems = set(problem_ids)
        if (report["inputs"]["domain"] != domain or not isinstance(problem_ids, list)
                or len(problem_ids) != len(problems) or len(problems) != plan["expected_problem_ids"]
                or not all(isinstance(name, str) and name for name in problems)
                or ("problem_ids" in plan and problems != set(plan["problem_ids"]))):
            raise ValueError("Domain or problem IDs differ from the benchmark plan")
        indexed = dict(rows)
        if len(indexed) != len(rows):
            raise ValueError("Duplicate measured cell")
        for (name, policy), result in indexed.items():
            if (name not in problems or policy not in counts or type(result["solved"]) is not bool
                    or result["solved"] != bool(result["proof"])
                    or result["solved"] == bool(result["failure_reason"])):
                raise ValueError("Invalid measured cell")
            if policy != baseline and ((name, baseline) not in indexed or indexed[name, baseline]["solved"]):
                raise ValueError("A proposer was measured outside the deduction failures")
            counts[policy] += 1
        if complete_file in files:
            expected = {(name, baseline) for name in problems}
            expected.update((name, policy) for name in problems if not indexed[name, baseline]["solved"]
                            for policy in proposers)
            if indexed.keys() != expected:
                raise ValueError("Completed domain has missing measurements")
    counts["deduction"] = counts.pop(baseline)
    status = manifest["status"]
    reported_counts = manifest["measured_cells"]
    if (not sum(counts.values()) or dict(counts) != reported_counts
            or any(type(count) is not int for count in reported_counts.values())
            or complete_domains != manifest["completed_domains"]
            or status not in {"complete", "time_limit_paused", "interrupted_or_failed"}
            or (status == "complete") != (len(complete_domains) == len(domains))):
        raise ValueError("Measured cells or completed domains disagree with the manifest")


def download(url, destination, plan_path=PLAN):
    import requests

    def storage_host(host):
        return (host in {API_HOST, "www.kaggle.com", "storage.googleapis.com"}
                or host.endswith(".storage.googleapis.com")
                or host.endswith(".kaggleusercontent.com"))

    if not safe_host(url, storage_host):
        raise RecoveryError("Kaggle returned an unexpected archive download endpoint.")
    destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if destination.exists():
        validate_archive(destination, plan_path)
        return "already_saved"
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            size = 0
            with requests.Session() as session:
                # Signed storage GETs use a fresh session with no Kaggle auth or netrc.
                session.trust_env = False
                with session.get(url, stream=True, allow_redirects=False, timeout=(10, 60)) as response:
                    if response.status_code != 200:
                        raise RecoveryError("The archive download did not return HTTP 200.")
                    for chunk in response.iter_content(chunk_size=128 * 1024):
                        size += len(chunk)
                        if size > MAX_BYTES:
                            raise RecoveryError("The benchmark archive exceeds the download size limit.")
                        stream.write(chunk)
            stream.flush()
            validate_archive(temporary, plan_path)
            os.link(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)
    return "saved"


def recover(job, download_requested, local_directory, plan_path=PLAN):
    from kagglesdk.kernels.types.kernels_api_service import (
        ApiGetKernelSessionStatusRequest, ApiListKernelSessionOutputRequest,
    )

    archive_name = json.loads(plan_path.read_text())["archive"]
    if archive_name not in {"zpd-results-cpu.zip", ARCHIVE}:
        raise RecoveryError("Unexpected archive name.")
    credential = local_directory / "access_token"
    if credential.resolve() != credential or not credential.is_file():
        raise RecoveryError("The repository .kaggle/access_token file is required.")
    token = credential.read_text().strip()
    if not token or any(char.isspace() for char in token):
        raise RecoveryError("The repository access-token file must contain a single token.")
    with kaggle_service(token) as service:
        reply = service.get_kernel_session_status(bind(ApiGetKernelSessionStatusRequest(), job))
        state = getattr(reply.status, "name", "")
        state = state if state in STATES else "UNKNOWN"
        print(json.dumps({"status": state, "version": job[2]}), flush=True)
        if not download_requested or state != "COMPLETE":
            return
        owner, name, job_version = job
        target = local_directory / "outputs" / owner / name / f"v{job_version}" / archive_name
        if not target.resolve().is_relative_to(local_directory):
            raise RecoveryError("The local archive destination escapes the ignored output directory.")
        if target.exists():
            validate_archive(target, plan_path)
            print(json.dumps({"archive": "already_saved"}))
            return
        location = archive_url(service, bind(ApiListKernelSessionOutputRequest(), job), archive_name)
    print(json.dumps({"archive": download(location, target, plan_path)}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", nargs="?", help="owner/notebook, or use the saved local receipt")
    parser.add_argument("--version", type=int, help="Kaggle notebook version")
    parser.add_argument("--download", action="store_true", help="save the known archive after completion")
    pilots = parser.add_mutually_exclusive_group()
    pilots.add_argument("--cpu-large-sixty", action="store_true", help="use the larger-model 60-case CPU plan and receipt")
    pilots.add_argument("--cpu-sixty", action="store_true", help="use the 60-case parallel CPU benchmark plan and receipt")
    pilots.add_argument("--ag1-pilot", action="store_true", help="use the private CPU AG1 pilot plan and receipt")
    pilots.add_argument("--memory-pilot", action="store_true", help="use the larger-memory pilot plan and receipt")
    pilots.add_argument("--pilot", action="store_true", help="use the four-case external pilot plan and receipt")
    args = parser.parse_args()
    local_directory = ROOT / ".kaggle"
    plan_path = PILOT_PLAN if args.pilot else PLAN
    receipt = local_directory / ("external-pilot-job.json" if args.pilot else "jobs.json")
    if args.memory_pilot:
        plan_path = ROOT / "kaggle/cloud_memory_pilot_plan.json"
        receipt = local_directory / "memory-pilot-job.json"
    if args.cpu_large_sixty:
        plan_path = ROOT / "kaggle/cloud_cpu_large_sixty_plan.json"
        receipt = local_directory / "cpu-large-sixty-job.json"
    if args.cpu_sixty:
        plan_path = ROOT / "kaggle/cloud_cpu_sixty_plan.json"
        receipt = local_directory / "cpu-sixty-job.json"
    if args.ag1_pilot:
        plan_path = ROOT / "kaggle/cloud_ag1_pilot_plan.json"
        receipt = local_directory / "ag1-pilot-job.json"
    try:
        job = job_reference(args.job, args.version, receipt, json.loads(plan_path.read_text())["archive"])
        if args.download and job[2] is None:
            raise RecoveryError("Supply an exact notebook version when saving a benchmark archive.")
        recover(job, args.download, local_directory, plan_path)
    except RecoveryError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1) from None
    except Exception as error:
        # SDK/HTTP exceptions can include sensitive response bodies or signed URLs.
        print(f"Kaggle recovery failed ({type(error).__name__}).", file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
