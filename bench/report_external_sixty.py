"""Write comparable progress and proof counts from verified local and hosted measurements."""

import argparse
from collections import Counter, defaultdict
import json

from bench.latvia.scan_plan import ROOT, sha256

LOCAL = ROOT / "results/compare-external/jgex-sixty"
CLOUD = ROOT / "results/compare-cloud"
MODELS = {
    "ddar": "Deduction control",
    "smollm2_135m": "SmolLM2-135M-Instruct",
    "smollm2_360m": "SmolLM2-360M-Instruct",
    "qwen3_0_6b_base": "Qwen3-0.6B-Base",
    "qwen25_1_5b": "Qwen2.5-1.5B-Instruct",
    "genesisgeo": "GenesisGeo",
    "ag1": "AlphaGeometry",
}
DOMAINS = ("full", "circles", "no_similarity")


def read(path):
    return json.loads(path.read_text())


def report_rows(path):
    doc = read(path)
    if "measurements" in doc:
        return doc["measurements"]
    return [
        dict(row, name=n, policy=p)
        for key, row in doc["rows"].items()
        for n, p in [json.loads(key)]
    ]


def local_rows():
    rows = {}
    manifest_path = LOCAL / "inputs.json"
    manifest = read(manifest_path)
    manifest_hash = sha256(manifest_path)
    for domain in DOMAINS:
        pilot = LOCAL.parent / "jgex-four" / (domain + ".json")
        if sha256(pilot) != manifest["source_reports"][domain]:
            raise ValueError(f"Four-case report differs from the manifest: {pilot}")
        for r in report_rows(pilot):
            rows[domain, r["name"], r["policy"]] = r
    for path in (LOCAL / "records").rglob("*.json"):
        doc = read(path)
        r = doc["result"]
        k = (doc["domain"], r["name"], r["policy"])
        expected_path = LOCAL / "records" / k[0] / k[2] / (k[1] + ".json")
        if (
            k in rows
            or path != expected_path
            or doc["inputs_sha256"] != manifest_hash
            or doc["cpu"] not in manifest["cpu_pool"]
            or k[0] not in DOMAINS
            or k[1] not in manifest["names"]
            or k[2] not in MODELS
        ):
            raise ValueError(f"Duplicate or inconsistent measurement in {path}")
        rows[k] = r
    for (domain, name, policy), record in rows.items():
        if record["solved"] != bool(record["proof"]) or record["solved"] == bool(
            record["failure_reason"]
        ):
            raise ValueError(f"Outcome disagrees with returned proof for {domain}/{name}/{policy}")
        if policy != "ddar" and rows[domain, name, "ddar"]["solved"]:
            raise ValueError(f"Proposer ran on a successful control for {domain}/{name}")
    return rows


def groups(rows):
    out = defaultdict(list)
    for (_, _, policy), row in rows.items():
        out[policy].append(row)
    return out


def tally(sample):
    c = Counter()
    for r in sample:
        reason = r["failure_reason"] or ""
        if r["solved"]:
            key = "proof"
        elif reason.startswith(
            ("time limit", "load time limit", "CPU time limit", "load limit")
        ):
            key = "time"
        elif reason.startswith("memory limit"):
            key = "memory"
        elif reason.startswith("DDAR saturated"):
            key = "saturation"
        else:
            key = "other"
        c[key] += 1
        c["loading"] += bool(r["failure_reason"] and r["load_time"] == r["wall_time"])
        c["auxiliary"] += bool(r["solved"] and r["aux"])
        c["calls"] += bool(r["tool_calls"].get(r["policy"]))
    if len(sample) != sum(
        c[k] for k in ("proof", "time", "memory", "saturation", "other")
    ):
        raise ValueError("Outcomes do not partition the measurements")
    return c


def render_table(rows, policies):
    lines = [
        "| Policy | Measured | Proofs | After adding a point | Time limit | Memory limit | Deduction exhausted | Other stop |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    data = groups(rows)
    for p in policies:
        sample = data[p]
        counts = tally(sample)
        lines.append(
            "| "
            + " | ".join(
                map(
                    str,
                    [
                        MODELS[p],
                        len(sample),
                        *(
                            counts[k]
                            for k in (
                                "proof",
                                "auxiliary",
                                "time",
                                "memory",
                                "saturation",
                                "other",
                            )
                        ),
                    ],
                )
            )
            + " |"
        )
    return lines


def domain_table(rows, model_count):
    lines = [
        "| Rule set | Deduction controls | Pairs eligible so far | Model attempts / eligible attempts | Proofs after adding a point |",
        "|---|---:|---:|---:|---:|",
    ]
    for domain in DOMAINS:
        domain_rows = [r for (d, _, _), r in rows.items() if d == domain]
        controls = [r for r in domain_rows if r["policy"] == "ddar"]
        remaining = sum(not r["solved"] for r in controls)
        proofs = sum(bool(r["solved"] and r["aux"]) for r in domain_rows)
        lines.append(
            f"| {domain} | {len(controls)} | {remaining} | {len(domain_rows) - len(controls)} / {remaining * model_count} | {proofs} |"
        )
    return lines


def construction_results(rows):
    gains = [(d, n, p, r) for (d, n, p), r in rows.items() if r["solved"] and r["aux"]]
    if not gains:
        return [
            "No measured external model returned a proof after adding a point. A fastest successful external proposer cannot be identified from these observations."
        ]
    lines = [
        "| Rule set | Problem | Policy | Seconds from process start to proof | Seconds after loading |",
        "|---|---|---|---:|---:|",
    ]
    for domain, name, policy, r in sorted(gains):
        lines.append(
            f"| {domain} | {name} | {MODELS[policy]} | {r['wall_time']:.2f} | {r['wall_time'] - r['load_time']:.2f} |"
        )
    return lines


def model_calls(rows, policies):
    data = groups(rows)
    lines = [
        "| Proposer | Attempts stopped during loading | Attempts with a recorded proposer call | Of those, attempts with at least two deduction calls |",
        "|---|---:|---:|---:|",
    ]
    for policy in policies:
        if policy == "ddar":
            continue
        sample = data[policy]
        called = [r for r in sample if r["tool_calls"].get(policy)]
        additional = sum(r["ddar_calls"] > 1 for r in called)
        lines.append(f"| {MODELS[policy]} | {tally(sample)['loading']} | {len(called)} | {additional} |")
    lines.extend(["", "A completed call can return an unusable suggestion. An interrupted worker can lose its call counters. The last column uses only calls retained in the saved records."])
    return lines


def hosted_coverage(rows):
    eligible = {
        (d, n) for (d, n, p), r in rows.items() if p == "ddar" and not r["solved"]
    }
    hosted = defaultdict(set)
    sources = []
    for tag in ("cpu-sixty", "cpu-large-sixty"):
        directory = CLOUD / tag
        if not (directory / "verification.json").is_file():
            continue
        sources.append(f"[{tag}](../../compare-cloud/{tag}/)")
        for domain in DOMAINS:
            for suffix in (".json", ".partial.json"):
                path = directory / (domain + suffix)
                if not path.is_file():
                    continue
                for row in report_rows(path):
                    if row["policy"] != "ddar":
                        hosted[row["policy"]].add((domain, row["name"]))
    if not sources:
        return []
    lines = [
        "",
        "## Which conditions have been tested on either CPU host?",
        "",
        "This coverage table uses the local eligibility list as a reference. It counts distinct problem and rule-set pairs for each model. The two environments have their own deduction controls, timing and engine versions. A pair tested on both counts once in the coverage column. Proof outcomes and timings remain separate by host. "
        + " · ".join(sources),
        "",
        f"| Model | Local pairs | Hosted pairs also eligible locally | Paired across hosts | Tested on either host, out of {len(eligible)} |",
        "|---|---:|---:|---:|---:|",
    ]
    totals = Counter()
    for model in MODELS:
        if model == "ddar":
            continue
        local = {(d, n) for (d, n, p) in rows if p == model}
        if not local <= eligible:
            raise ValueError("A locally measured proposer was ineligible")
        remote = hosted[model] & eligible
        values = [len(local), len(remote), len(local & remote), len(local | remote)]
        for i, v in enumerate(values):
            totals[i] += v
        totals["outside"] += len(hosted[model] - eligible)
        lines.append(f"| {MODELS[model]} | " + " | ".join(map(str, values)) + " |")
    lines.extend(
        [
            "| **Total across six models** | "
            + " | ".join(str(totals[i]) for i in range(4))
            + " |",
            "",
            f"Together these CPU studies measured {totals[3]} of the {len(eligible) * 6} nominal local conditions on at least one host. A further {totals['outside']} hosted model conditions were eligible only under the hosted deduction controls.",
        ]
    )
    return lines


def local_readme(rows):
    data = read(LOCAL / "summary.json")
    controls = {k: r for k, r in rows.items() if k[2] == "ddar"}
    eligible = sum(not r["solved"] for r in controls.values()) * 6
    n = len(rows) - len(controls)
    if (
        len(rows) != data["total_measured"]
        or n != data["proposer_measured"]
        or eligible != data["eligible_proposer_cells_known"]
        or len(controls) != 180
    ):
        raise ValueError("Snapshot disagrees with validated local summary")
    complete = len(
        [
            1
            for d, name, p in controls
            if not controls[d, name, p]["solved"]
            and all((d, name, m) in rows for m in MODELS if m != "ddar")
        ]
    )
    lines = [
        "# Six external proposers on the sixty JGEX problems",
        "",
        f"The CPU study measured all 180 deduction controls. The {eligible // 6} unproved domain–problem pairs were eligible for six external models, giving {eligible} planned model attempts. The saved snapshot contains **{n} of {eligible} attempts ({100 * n / eligible:.1f}%)**. All six models have measurements on {complete} eligible pairs. The four-case pilot supplied 12 of the controls and 72 of the model attempts. [Protocol](protocol.md) · [Input and environment fingerprints](inputs.json) · [Verified counts and exact stop reasons](summary.json)",
        "",
        *render_table(rows, MODELS),
        "",
        *domain_table(rows, 6),
        "",
        *model_calls(rows, MODELS),
        "",
        *construction_results(rows),
        *hosted_coverage(rows),
        "",
        "In the separately completed four-policy study, Geo-LM mini recovered JGEX L058-9 under full rules after proposing the midpoint of AB. That run took 45.73 seconds including loading and 39.43 seconds after loading. The other three light policies did not return a proof after an auxiliary on that cohort. The saved timing is for the complete solve, including testing the proposal. [Light-policy measurements](../../compare-full/) · [Successful local record](../../compare-full/records/full/mini/examples/complete2/014/complete_007_7_Book_LLL_L058-9.gex.json)",
        "",
        "A time or host-memory limit can occur before the proposer returns its first suggestion. The raw records distinguish load time, search time, completed tool calls and recorded auxiliary points. Unobserved tool invocations cannot be scored. The fixed order, resource limits and hardware affect comparisons between models. [Individual new measurements](records/) · [Four reused problems](../jgex-four/) · [Separate light-policy study](../../compare-full/) · [Hosted experiments](../../compare-cloud/)",
        "",
        "From the repository root with the single-threaded research environment active, run `python -m bench.compare_external_sixty` to verify the input fingerprints and reproduce the saved summary. Resume the same local profile at niceness 8 using `nice -n 8 python -m bench.compare_external_sixty --until YYYY-MM-DDTHH:MM:SS+00:00` with a future cutoff. Each completed new measurement is saved atomically.",
    ]
    (LOCAL / "README.md").write_text("\n".join(lines) + "\n")


def paper_snapshot(rows):
    controls = [r for (_, _, p), r in rows.items() if p == "ddar"]
    attempts = [r for (_, _, p), r in rows.items() if p != "ddar"]
    expected = sum(not r["solved"] for r in controls) * 6
    successes = sum(bool(r["solved"] and r["aux"]) for r in attempts)
    if len(controls) != 180 or len(attempts) > expected:
        raise ValueError("Invalid local study count for the paper")
    n = len(attempts)
    controls_solved = sum(r["solved"] for r in controls)
    initial = sum(bool(r["solved"] and not r["aux"] and r["depth"] == 0) for r in attempts)
    if successes + initial != sum(r["solved"] for r in attempts):
        raise ValueError("A local proof has an unclassified construction history")
    completion = "Vietējā datorā pabeidza" if n == expected else "Līdz mērījumu termiņam veica"
    paragraphs = [
        f"Ārējo modeļu 60 JGEX uzdevumu izlasē dedukcija deva izdruku {controls_solved} no 180 uzdevuma un jomas pāriem. "
        f"{completion} {n} no {expected} paredzētajiem modeļu mēģinājumiem pēc neveiksmīgas dedukcijas. "
        f"Atkārtotā sākotnējā dedukcija deva {initial} izdrukas. "
        + (f"Ar modeļa piedāvātu palīgpunktu pierādījumu ieguva {successes} mēģinājumos." if successes
           else "Pēc modeļa piedāvāta palīgpunkta pievienošanas pierādījumu neieguva nevienā mēģinājumā.")
    ]
    if n == expected:
        macros = ROOT / "zpd_darbs/tables/external_final_meta.tex"
        macros.write_text(
            f"\\newcommand{{\\localExternalAttempts}}{{{n}}}\n"
            f"\\newcommand{{\\localExternalAuxProofs}}{{{successes}}}\n"
        )
    hosted = []
    qwen_unmeasured = False
    for tag in ("cpu-sixty", "cpu-large-sixty"):
        f = CLOUD / tag / "verification.json"
        if not f.exists():
            continue
        counts = read(f)["measured"]
        if tag == "cpu-sixty":
            hosted.append(f"{counts['smollm2_135m'] + counts['smollm2_360m']} SmolLM2")
        else:
            hosted.append(f"{counts['genesisgeo']} GenesisGeo")
            qwen = counts['qwen3_0_6b_base'] + counts['qwen25_1_5b']
            if qwen:
                hosted.append(f"{qwen} Qwen")
            qwen_unmeasured = not qwen
    if hosted:
        paragraphs.append(
            "Kaggle CPU vidē veica " + " un ".join(hosted) + " mēģinājumus. "
            + ("Līdz termiņam Qwen pārbaudes tur nesākās. " if qwen_unmeasured else "")
            + "Katrā vidē dedukciju mērīja atsevišķi."
        )
    path = ROOT / "zpd_darbs/tables/external_progress.tex"
    path.write_text(
        "% Generated by bench.report_external_sixty from verified local and hosted results.\n"
        + " ".join(paragraphs)
        + "\n"
    )


def hosted_readme(tag, rows):
    directory = CLOUD / tag
    verified = read(directory / "verification.json")
    manifest = read(directory / "benchmark-manifest.json")
    plan = manifest["plan"]
    observations = {}
    links = []
    for domain in DOMAINS:
        files = list(directory.glob(domain + ".json")) + list(
            directory.glob(domain + ".partial.json")
        )
        if len(files) > 1:
            raise ValueError("Duplicate domain reports")
        if not files:
            continue
        path = files[0]
        links.append(f"[{domain}]({path.name})")
        for r in report_rows(path):
            observations[domain, r["name"], r["policy"]] = r
    baseline = sum(k[2] == "ddar" for k in observations)
    comparisons = Counter()
    for k, r in observations.items():
        if k not in rows or k[2] != "ddar":
            continue
        comparisons["paired"] += 1
        comparisons["same"] += (
            r["failure_reason"] == rows[k]["failure_reason"]
            and r["solved"] == rows[k]["solved"]
        )
        comparisons["both_proved"] += r["solved"] and rows[k]["solved"]
        comparisons["hosted_only"] += r["solved"] and not rows[k]["solved"]
        comparisons["local_only"] += rows[k]["solved"] and not r["solved"]
    if (
        len(observations) != sum(verified["measured"].values())
        or baseline != verified["measured"]["deduction"]
    ):
        raise ValueError("Verified hosted counts disagree")
    title = {
        "cpu-sixty": "SmolLM2 on the hosted sixty-problem CPU cohort",
        "cpu-large-sixty": "GenesisGeo and Qwen on the hosted sixty-problem CPU cohort",
        "memory-pilot": "Hosted GPU pilot with an 8,192 MiB host-memory limit",
    }[tag]
    domains = list(verified["domains"].values())
    runtime = domains[0]["runtime"] if domains else {}
    device = runtime.get("cuda") or runtime.get("cpu_models", "unspecified")
    if isinstance(device, dict):
        device = device.get("name", device)
    if isinstance(device, list):
        device = " / ".join(map(str, device))
    lines = [
        f"# {title}",
        "",
        f"The exact-version archive contains {baseline} deduction controls and {len(observations) - baseline} model attempts. It covers {len(manifest['completed_domains'])} of {len(plan['domains'])} rule sets in full. The manifest labels its coverage `{verified['status']}`. Each proposer was eligible only after its own hosted deduction control left the problem unsolved. The runtime reported {device}. [Verified counts and input fingerprints](verification.json) · [Recovered manifest](benchmark-manifest.json)",
        "",
        *render_table(observations, ["ddar", *plan["proposers"]]),
        "",
        *domain_table(observations, len(plan["proposers"])),
        "",
        *model_calls(observations, plan["proposers"]),
        "",
        *construction_results(observations),
        "",
        f"Among {comparisons['paired']} controls paired with the local external-model study, {comparisons['same']} had matching proof status and stop reason. Both hosts returned a proof on {comparisons['both_proved']} pairs. The hosted control alone proved {comparisons['hosted_only']} pairs, and the local control alone proved {comparisons['local_only']}. Time-limited coverage depends on the environment. [Local study](../../compare-external/jgex-sixty/)",
        "",
        "The machine-readable reports give exact load and wall times, memory limits and tool counters for measured cells. A watchdog stop can leave the number of model calls unknown. "
        + " · ".join(links),
    ]
    (directory / "README.md").write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "study",
        choices=("local", "cpu-sixty", "cpu-large-sixty", "memory-pilot", "progress"),
    )
    args = parser.parse_args()
    rows = local_rows()
    if args.study == "local":
        local_readme(rows)
        paper_snapshot(rows)
    elif args.study == "progress":
        new = [
            p.stat().st_mtime
            for p in (LOCAL / "records").rglob("*.json")
            if p.relative_to(LOCAL / "records").parts[1] != "ddar"
        ]
        counts = groups(rows)
        measured = len(rows) - len(counts["ddar"])
        eligible = sum(not r["solved"] for r in counts["ddar"]) * 6
        progress = f"{measured}/{eligible} proposer cells, {len(counts['ddar'])} controls"
        if len(new) > 1 and max(new) > min(new):
            rate = (len(new) - 1) * 3600 / (max(new) - min(new))
            progress += f", {rate:.1f} new cells per hour, {(eligible - measured) / rate:.1f} more hours at this rate (from local file timestamps)"
        print(progress)
    else:
        hosted_readme(args.study, rows)


if __name__ == "__main__":
    main()
