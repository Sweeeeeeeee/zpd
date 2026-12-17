"""Reconcile construction predictions, official scores and bounded scanner runs."""

import argparse
from collections import Counter
import gzip
import hashlib
from itertools import combinations
import json
from math import comb
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from bench.construction_depth import cohorts
from bench.imo_student_scores import compare, shorter_first
from bench.latvia.scan import write_json
from datagen.audit_genesisgeo_split import example_keys

ROOT = Path(__file__).resolve().parents[1]
ISO_IMO = ROOT / "results/local-cpu/imo"
NNV = ROOT / "results/latvia-audit/official-scores/nnv-2025-round5"
DIFFICULTY = ROOT / "results/difficulty"
SPLIT = ROOT / "geo-lm/runs/local-dec10-data/genesisgeo-figure-v1"
BOOTSTRAP_DRAWS = 3000
BOOTSTRAP_SEED = 20261214
PROFILES = ("medium", "medium-gated")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def reference_format(text):
    # Match the scorer's exact target normalization.
    return " ".join(text.replace(";", " ; ").replace(",", " , ").split())


def split_evidence(folder):
    manifest = load(folder / "split.json")
    figures = {}
    for kind in ("train", "val", "test"):
        raw = (folder / f"{kind}.txt").read_bytes()
        lines = raw.decode().splitlines()
        if sha256(raw) != manifest["sha256"][kind] or len(lines) != manifest["rows"][kind]:
            raise ValueError(f"{kind} differs from the frozen figure-split manifest")
        figures[kind] = {example_keys(line)[1] for line in lines}
        if kind == "test":
            test = lines
    overlap = {f"{a}/{b}": len(figures[a] & figures[b]) for a, b in combinations(figures, 2)}
    if any(overlap.values()):
        raise ValueError("A normalized figure occurs on both sides of a split")
    return test, {**manifest, "unique_figures": {k: len(v) for k, v in figures.items()}, "figure_overlap": overlap}


def prediction_evidence(test, metrics, compressed, data_hash, *, beam_width=4):
    rows = [json.loads(line) for line in gzip.decompress(compressed).splitlines()]
    if (metrics["data_sha256"] != data_hash or metrics["predictions_sha256"] != sha256(compressed)
            or metrics["beam"] != beam_width or metrics["max_new_tokens"] != 64
            or metrics["problems"] != len(test) or len(rows) != len(test)):
        raise ValueError("Held-out evidence differs from the frozen test or decoding setup")
    values = []
    for i, (line, row) in enumerate(zip(test, rows, strict=True)):
        reference = reference_format(line.partition("<aux>")[2])
        if row["i"] != i or row["target"] != reference or len(row["candidates"]) > metrics["beam"]:
            raise ValueError(f"Prediction row {i} does not match the test reference and rank budget")
        finished = [c["finished"] is True and c["text"] == reference for c in row["candidates"]]
        first_clause = reference.partition(";")[0].strip()
        first_clause_match = any(c["finished"] and c["text"].partition(";")[0].strip() == first_clause
                                 for c in row["candidates"])
        standalone_match = any(c["finished"] and c["translatable"] and c["text"] == first_clause
                               for c in row["candidates"])
        # A usable one-point suggestion need not reconstruct the whole reference.
        values.append([bool(finished and finished[0]), any(finished),
                       any(c["finished"] and c["translatable"] for c in row["candidates"]),
                       sum(c["finished"] is True for c in row["candidates"]), len(row["candidates"]),
                       first_clause_match, standalone_match])
    total = np.sum(values, axis=0).tolist()[:3]
    if total != [metrics[key] for key in ("top1_hits", "beam_hits", "with_translatable")]:
        raise ValueError("Recomputed predictions disagree with the reported totals")
    return np.asarray(values, dtype=np.int64)


def archive_models(test, data_hash):
    records = load(DIFFICULTY / "dec09-model-test/top-four-current.json")["models"]
    for item in records:
        path = ROOT / item["eval_source"]
        metrics = load(path.parent / "test.json")
        if metrics["checkpoint_sha256"] != item["checkpoint_sha256"] or metrics["step"] != item["step"]:
            raise ValueError(f"Checkpoint provenance differs for {item['model']}")
        values = prediction_evidence(test, metrics, path.read_bytes(), data_hash)
        name = item["model"].lower().replace(" swiglu", "-gated")
        seed = 2 if name in PROFILES else int(item["run"].rsplit("seed", 1)[1])
        yield name, seed, metrics, values


def kaggle_models(test, data_hash, path):
    with ZipFile(path) as evidence:
        manifest = json.loads(evidence.read("manifest.json"))
        if sorted(item["profile"] for item in manifest["states"]) != sorted(PROFILES):
            raise ValueError("The matched comparison requires exactly one record for each Medium profile")
        for item in manifest["states"]:
            profile = item["profile"]
            if profile not in PROFILES or item.get("run") != "complete" or item.get("test") != "complete":
                continue
            config = json.loads(evidence.read(f"{profile}/run.json"))
            metrics = json.loads(evidence.read(f"{profile}/test.json"))
            history = [json.loads(line) for line in evidence.read(f"{profile}/log.jsonl").splitlines()]
            previous = load(ROOT / "results/compare-cloud/dec09-t4-training" / profile / "run.json")
            expected = {**previous, "train": {**previous["train"], "seed": manifest["seed"]}}
            if (config["profile"] != profile or config["train"]["seed"] != manifest["seed"]
                    or config["train"]["max_steps"] != 10000 or history[-1]["step"] != 10000
                    or history[-1]["event"] != "finish"
                    or config["split"]["sha256"]["test"] != data_hash or config != expected):
                raise ValueError(f"Kaggle training did not match the design for {profile}")
            rows = evidence.read(f"{profile}/test-predictions.jsonl.gz")
            yield profile, manifest["seed"], metrics, prediction_evidence(test, metrics, rows, data_hash)


def kaggle_runtime(path):
    with ZipFile(path) as evidence:
        names = set(evidence.namelist())
        manifest = json.loads(evidence.read("manifest.json"))
        runtimes = []
        for state in manifest["states"]:
            item = dict(state)
            profile = state["profile"]
            files = {f"{profile}/{name}" for name in ("hardware.jsonl", "run.json", "log.jsonl", "test.json")}
            if files <= names:
                settings = json.loads(evidence.read(f"{profile}/run.json"))
                hardware = json.loads(evidence.read(f"{profile}/hardware.jsonl").splitlines()[-1])
                completed = json.loads(evidence.read(f"{profile}/log.jsonl").splitlines()[-1])
                metrics = json.loads(evidence.read(f"{profile}/test.json"))
                item.update(python=hardware["python"], torch=hardware["torch"], cuda_device=hardware["accelerator"],
                            precision=settings["train"]["precision"], last_step=completed["step"],
                            training_seconds=completed.get("session_seconds"), test_seconds=metrics["seconds"],
                            checkpoint_step=metrics["step"])
            runtimes.append(item)
    return {"seed": manifest["seed"], "evidence_sha256": sha256(path.read_bytes()), "runs": runtimes}


def clustered_samples(values, included, groups):
    """Bootstrap per-example rates by resampling whole normalized figures."""
    numerators = np.bincount(groups, weights=values * included)
    denominators = np.bincount(groups, weights=included)
    represented = denominators > 0
    numerators, denominators = numerators[represented], denominators[represented]
    generator = np.random.default_rng(BOOTSTRAP_SEED)
    size = len(denominators)
    draws = generator.integers(size, size=(BOOTSTRAP_DRAWS, size))
    return numerators[draws].sum(axis=1) / denominators[draws].sum(axis=1)


def interval(draws):
    return [round(float(x), 6) for x in np.quantile(draws, (0.025, 0.975))]


def strata(test):
    groups = {}
    points = []
    lengths = []
    clusters = []
    for line in test:
        prompt, _, aux = line.partition("<aux>")
        figure = example_keys(line)[1]
        clusters.append(groups.setdefault(figure, len(groups)))
        points.append(sum(len(clause.partition(":")[0].split())
                          for clause in aux.split(";") if clause.strip()))
        lengths.append(len(reference_format(prompt).split()))
    groups = np.asarray(clusters)
    points = np.asarray(points)
    lengths = np.asarray(lengths)
    cutoff = int(np.median(lengths))
    if int(points.min()) != 1:
        raise ValueError("Construction reference contains a zero-point row")
    base = {"all": points > 0, "one": points == 1, "two": points == 2, "three_plus": points >= 3,
            "multiple": points >= 2, "short": lengths <= cutoff, "long": lengths > cutoff}
    for name in ("short", "long"):
        for count in ("one", "multiple"):
            base[f"{name}_{count}"] = base[name] & base[count]
    return groups, cutoff, base


def count_and_interval(values, included, groups):
    hits = int(values[included].sum())
    return {"hits": hits, "rate": round(hits / int(included.sum()), 6),
            "figure_bootstrap_95": interval(clustered_samples(values, included, groups))}


def summarize_models(models, groups, partitions):
    outcomes = {}
    for name, seed, metadata, values in models:
        label = f"{name}-s{seed}"
        if label in outcomes:
            raise ValueError(f"Duplicate checkpoint identifier {label}")
        beam = values[:, 1]
        outcomes[label] = {
            "profile": name, "seed": seed, "step": metadata["step"],
            "checkpoint_sha256": metadata["checkpoint_sha256"],
            "predictions_sha256": metadata["predictions_sha256"],
            "exact_first": int(values[:, 0].sum()), "any_translatable": int(values[:, 2].sum()),
            "strata": {key: count_and_interval(beam, mask, groups) for key, mask in partitions.items()},
            "translatable_by_reference_count": {
                key: int(values[partitions[key], 2].sum()) for key in ("one", "two", "three_plus")},
        }
    return outcomes


def decoding_headroom(test, models, groups, partitions):
    from geo_lm.tokenizer import pretokenize

    prompts, references = zip(*(line.split("<aux>", 1) for line in test), strict=True)
    # Encode reserves BOS and the auxiliary marker for the prompt, and EOS for the target.
    prompt_size = np.asarray([len(pretokenize(prompt)) + 2 for prompt in prompts])
    reference_size = np.asarray([len(pretokenize(ref)) + 1 for ref in references])
    context = load(ROOT / "results/compare-cloud/dec09-t4-training/medium/run.json")["model"]["context_length"]
    feasible = (reference_size <= 64) & (prompt_size + reference_size <= context)
    result = {"context_tokens": context, "new_token_cap": 64, "reference_sizes": {}, "models": {}}
    for key in ("one", "two", "three_plus", "multiple"):
        mask = partitions[key]
        result["reference_sizes"][key] = {
            "rows": int(mask.sum()), "min_tokens_including_eos": int(reference_size[mask].min()),
            "median_tokens_including_eos": float(np.median(reference_size[mask])),
            "max_tokens_including_eos": int(reference_size[mask].max()),
            "above_generation_cap": int((mask & (reference_size > 64)).sum()),
            "above_context": int((mask & (prompt_size + reference_size > context)).sum()),
        }
    for name, seed, _, values in models:
        if name not in PROFILES:
            continue
        stats = {}
        for key in result["reference_sizes"]:
            mask = partitions[key]
            included = mask & feasible
            beam, finished, returned = values[:, 1], values[:, 3], values[:, 4]
            if beam[mask & ~feasible].any():
                raise ValueError(f"Reference above the token cap has an exact match for {name} seed {seed}")
            stats[key] = {
                "feasible_reference_rows": int(included.sum()),
                "in_budget_exact": count_and_interval(beam, included, groups),
                "no_finished_proposal": int((mask & (finished == 0)).sum()),
                "unfinished_proposals": int((returned[mask] - finished[mask]).sum()),
                "returned_proposals": int(returned[mask].sum()),
            }
        result["models"][f"{name}-s{seed}"] = stats
    return result


def reference_structure(line):
    reference = line.partition("<aux>")[2]
    clauses = [chunk.split(":", 1) for chunk in reference.split(";") if chunk.strip()]
    earlier = set()
    dependent = multi_point_clause = False
    for left, right in clauses:
        labels = left.split()
        arguments = {token for relation in right.split(",") for token in relation.split()[1:]}
        dependent |= bool(arguments & earlier)
        multi_point_clause |= len(labels) != 1
        earlier.update(labels)
    kind = "multi_point_clause" if multi_point_clause else "dependent" if dependent else "independent"
    return kind, len(clauses[0][0].split()) == 1


def dependency_report(test, models, groups, partitions):
    structures, single_start = zip(*(reference_structure(line) for line in test), strict=True)
    eligible = partitions["multiple"] & single_start
    structures = np.asarray(structures)
    subsets = {f"{count}_{kind}": partitions[count] & (structures == kind)
               for count in ("two", "three_plus") for kind in sorted(set(structures))}
    strata_counts = {key: int(mask.sum()) for key, mask in subsets.items()}
    results = {}
    for name, seed, _, values in models:
        if name not in PROFILES:
            continue
        results[f"{name}-s{seed}"] = {
            "whole_reference": {key: count_and_interval(values[:, 1], mask, groups)
                                for key, mask in subsets.items() if strata_counts[key]},
            "first_clause": {key: count_and_interval(values[:, col], eligible, groups)
                             for key, col in (("whole_reference", 1), ("any_completed", 5), ("standalone_translatable", 6))},
        }
    return {"counts": strata_counts, "multi_point_with_one_point_first_clause": int(eligible.sum()), "models": results}


def summarize_pairs(models, groups, partitions):
    model_rows = {(name, seed): values[:, 1] for name, seed, _, values in models}
    results = {}
    for _, seed in model_rows:
        if str(seed) in results or not all((name, seed) in model_rows for name in PROFILES):
            continue
        plain, gated = (model_rows[(name, seed)] for name in PROFILES)
        bins = {}
        for name, mask in partitions.items():
            a, b = plain[mask] != 0, gated[mask] != 0
            bins[name] = {
                "both": int(np.count_nonzero(a & b)), "plain_only": int(np.count_nonzero(a & ~b)),
                "gated_only": int(np.count_nonzero(b & ~a)), "neither": int(np.count_nonzero(~(a | b))),
                "gated_minus_plain_rate": round(float((gated[mask] - plain[mask]).mean()), 6),
                "figure_bootstrap_95": interval(clustered_samples(gated - plain, mask, groups)),
            }
        results[str(seed)] = bins
    return results


def repeated_misses(models, partitions):
    model_rows = {(name, seed): values[:, 1].astype(bool) for name, seed, _, values in models}
    if not all((name, seed) in model_rows for name in PROFILES for seed in (2, 11)):
        return None
    misses_2, misses_11 = [~(model_rows[(PROFILES[0], seed)] | model_rows[(PROFILES[1], seed)])
                           for seed in (2, 11)]
    return {stratum: {
        "rows": int(mask.sum()), "joint_miss_at_both_seeds": int((mask & misses_2 & misses_11).sum()),
        "joint_miss_only_seed2": int((mask & misses_2 & ~misses_11).sum()),
        "joint_miss_only_seed11": int((mask & ~misses_2 & misses_11).sum()),
        "matched_at_each_seed": int((mask & ~misses_2 & ~misses_11).sum()),
    } for stratum, mask in partitions.items() if stratum in ("all", "one", "two", "three_plus", "multiple")}


def binary_paired_p(left_only, right_only):
    n = left_only + right_only
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(left_only, right_only) + 1)) / 2**n)


def archive_report(path):
    source = load(path)
    primary = source["primary_pairs"]
    transcript = {"at_most_one_theme", "several_themes"}
    strata = {}
    for label, rows in (
        ("one_goal", [row for row in source["rows"] if row["goals"] == 1]),
        ("multiple_goals", [row for row in source["rows"] if row["goals"] > 1]),
        ("circle_related", [row for row in source["rows"] if row["eligible"]]),
        ("other", [row for row in source["rows"] if not row["eligible"]]),
    ):
        statuses = [[outcome["status"] for domains in row["outcomes"].values() for outcome in domains.values()]
                    for row in rows]
        strata[label] = {
            "entries": len(rows),
            "any_complete_parsed_transcript": sum(bool(transcript.intersection(s)) for s in statuses),
            "all_six_resource_limited": sum(all(status == "resource_limit" for status in s) for s in statuses),
        }
    return {"entries": source["entries"], "goal_submissions": source["goal_submissions"],
            "eligible_circle_entries": source["eligible"], "primary_pairs": primary,
            "exact_paired_p_two_sided": binary_paired_p(primary["full_only"], primary["circles_only"]),
            "descriptive_strata": strata, "summary_sha256": sha256(path.read_bytes())}


def scored_cohorts():
    imo = compare(ISO_IMO)
    depths = dict(cohorts())
    groups = []
    for edition in imo["editions"]:
        name = f"IMO {edition['year']}"
        by_number = {row["uzdevums"]: row for row in depths[name]}
        items = [{
            "number": row["number"], "ids": row["ids"], "points": row["total"],
            "mean": row["total"] / edition["contestants"], "full_marks": row["full_marks"],
            "depth": by_number[row["number"]]["dziļumi"],
            "position": (row["number"] - 1) % 3 + 1,
        } for row in edition["items"]]
        groups.append({"cohort": "IMO", "label": name, "participants": edition["contestants"], "items": items})
    marks = load(NNV / "scores.json")
    participants = marks["participants"]
    for homework in (1, 2):
        label = f"NNV {homework}. mājasdarbs"
        by_number = {row["uzdevums"]: row for row in depths[label]}
        items = [{
            "number": row["homework_item"], "ids": [str(row["item"])],
            "points": row["total_points"], "mean": row["total_points"] / participants,
            "full_marks": row["score_histogram_0_to_7"][-1],
            "depth": by_number[row["homework_item"]]["dziļumi"], "position": row["homework_item"],
        } for row in marks["items"] if row["homework"] == homework]
        groups.append({"cohort": "NNV", "label": f"NNV homework {homework}",
                       "participants": participants, "items": items})
    return groups, imo["predictions"]


def pair_score(groups, rule):
    report = {}
    for cohort in sorted({group["cohort"] for group in groups}):
        counts = dict.fromkeys(("correct", "reversed", "abstained", "equal_scores"), 0)
        for group in groups:
            if group["cohort"] != cohort:
                continue
            for left, right in combinations(group["items"], 2):
                scores = left["points"] - right["points"]
                order = rule(left, right)
                key = "equal_scores" if scores == 0 else (
                    "abstained" if order == 0 else "correct" if order * scores > 0 else "reversed")
                counts[key] += 1
        report[cohort] = counts
    return report


def budget_report(path, cohorts):
    payload = load(path)
    runs = {(row["cohort"], str(row["id"])): row["arms"] for row in payload["records"]}
    identifiers = {(group["cohort"], id_) for group in cohorts for row in group["items"] for id_ in row["ids"]}
    if runs.keys() != identifiers or len(runs) != len(payload["records"]):
        raise ValueError("Budget experiments differ from the scored cohort encodings")
    report = {}
    for arm in ("15s", "60s"):
        per_cohort = {}
        for cohort in ("IMO", "NNV"):
            attempts = [arms[arm] for (name, _), arms in runs.items() if name == cohort]
            per_cohort[cohort] = {"encoding_outcomes": dict(Counter(row["status"] for row in attempts)),
                                  "verified_encodings": sum(row.get("independently_verified") is True for row in attempts)}
        available = {}
        for group in cohorts:
            for row in group["items"]:
                results = [runs[(group["cohort"], id_)][arm] for id_ in row["ids"]]
                # All encodings of a problem must agree before it contributes a ranking.
                verified = {result.get("independently_verified") is True for result in results}
                available[tuple(row["ids"])] = next(iter(verified)) if len(verified) == 1 else None
        def rank(left, right):
            a, b = (available[tuple(row["ids"])] for row in (left, right))
            return 0 if a is None or b is None else int(a) - int(b)
        report[arm] = {"outcomes": per_cohort, "verified_availability_ranking": pair_score(cohorts, rank)}
    for cohort in ("IMO", "NNV"):
        transitions = Counter((arms["15s"]["status"], arms["60s"]["status"])
                              for (name, _), arms in runs.items() if name == cohort)
        report[cohort + "_transitions"] = [{"15s": a, "60s": b, "count": n}
                                            for (a, b), n in sorted(transitions.items())]
    return report


def slicing_report(path, baseline_path):
    followup = load(path)
    baseline = load(baseline_path)
    if (followup["baseline_sha256"] != sha256(baseline_path.read_bytes())
            or followup["budget"] != baseline["protocol"]["budgets"]["60s"]
            or followup["cpu"] != baseline["logical_cpu"]
            or any(followup["source_sha256"].get(name) != digest for name, digest in baseline["source_sha256"].items())):
        raise ValueError("The scheduling study and its reference budget do not match")
    comparison = []
    for before, after in zip(baseline["records"], followup["records"], strict=True):
        if any(before[key] != after[key] for key in ("cohort", "id", "input", "domain")):
            raise ValueError("The scheduling study changed a frozen encoding")
        original, repeated = before["arms"]["60s"], after["arms"]["normal"]
        if original["status"] != repeated["status"]:
            comparison.append({"cohort": before["cohort"], "id": before["id"],
                               "budget_study": original["status"], "normal_repeat": repeated["status"]})
    return {"protocol_sha256": followup["protocol_sha256"], "encodings": len(followup["records"]),
            "by_cohort": followup["summary"], "normal_60s_status_changes_in_repeat": comparison}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", type=Path, default=SPLIT)
    parser.add_argument("--budget", type=Path)
    parser.add_argument("--slicing", type=Path)
    parser.add_argument("--kaggle-evidence", type=Path)
    opts = parser.parse_args()
    if opts.slicing and not opts.budget:
        parser.error("The scheduling study requires its original --budget report")
    test, split = split_evidence(opts.split)
    groups, cutoff, partitions = strata(test)
    models = list(archive_models(test, split["sha256"]["test"]))
    if opts.kaggle_evidence:
        models.extend(kaggle_models(test, split["sha256"]["test"], opts.kaggle_evidence))
    human, imo_baselines = scored_cohorts()
    report = {
        "split": split,
        "holdout": {"beam": 4, "max_new_tokens": 64,
                    "reference_point_definition": "Count left-hand point names in the supplied reference.",
                    "prompt_length_definition": "Whitespace fields after separating commas and semicolons.",
                    "short_prompt_max": cutoff,
                    "bootstrap": {"unit": "normalized starting figure", "draws": BOOTSTRAP_DRAWS,
                                  "seed": BOOTSTRAP_SEED, "interval": "95% percentile"},
                    "strata": {key: {"rows": int(mask.sum()), "figures": int(np.unique(groups[mask]).size)}
                               for key, mask in partitions.items()},
                    "models": summarize_models(models, groups, partitions),
                    "decoding_headroom": decoding_headroom(test, models, groups, partitions),
                    "reference_dependencies": dependency_report(test, models, groups, partitions),
                    "seed_pair_miss_overlap": repeated_misses(models, partitions),
                    "matched_medium_pairs": summarize_pairs(models, groups, partitions)},
        "scores": {"cohorts": human, "imo_prior_baselines": imo_baselines,
                   "construction_depth": pair_score(human, lambda a, b: shorter_first(a["depth"], b["depth"])),
                   "position": pair_score(human, lambda a, b: b["position"] - a["position"]),
                   "maximum_item_score": 7},
        "archive": archive_report(DIFFICULTY / "dec09-low-resource/summary.json"),
    }
    if opts.budget:
        report["scanner_budgets"] = budget_report(opts.budget, human)
    if opts.slicing:
        report["scanner_slicing"] = slicing_report(opts.slicing, opts.budget)
    if opts.kaggle_evidence:
        report["kaggle_replication"] = kaggle_runtime(opts.kaggle_evidence)
    opts.output.parent.mkdir(parents=True, exist_ok=True)
    write_json(opts.output, report)
    print(f"Difficulty evidence written to {opts.output}")


if __name__ == "__main__":
    main()
