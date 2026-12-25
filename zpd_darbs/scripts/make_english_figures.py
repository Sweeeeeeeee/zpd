"""Build the research papers' charts and TeX tables from verified study output."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ANALYSIS = ROOT / "results/difficulty/dec14/analysis.json"
OUTPUT = ROOT / "zpd_darbs/darbs/english-figures"
LATVIAN_OUTPUT = OUTPUT.with_name("latvian-figures")
PROPOSAL_BUDGET = ROOT / "results/difficulty/dec15/proposal-budget.json"
POINT_BINS = ("one", "two", "three_plus")
MODEL_NAMES = {"small": "Small", "medium": "Medium", "medium-gated": "Medium SwiGLU", "large": "Large"}
LV_POINT_LABELS = ("1 punkts", "2 punkti", "3+ punkti")
NAVY, AMBER = "#20597C", "#A64F13"
GREY = "#4B5664"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "pdf.fonttype": 42,
    "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
    "axes.labelcolor": "#25333F", "text.color": "#182631", "xtick.color": GREY, "ytick.color": GREY,
})


def percent(x):
    return f"{100 * x:.1f}"


def row(*cells):
    return " & ".join(map(str, cells)) + r" \\"


def save_table(folder, name, rows):
    (folder / f"{name}.tex").write_text("\n".join(rows) + "\n", encoding="utf-8")


def construction_chart(holdout, output, *, latvian=False):
    models = [(key, model) for key, model in holdout["models"].items() if model["profile"] in ("medium", "medium-gated")]
    x = np.arange(len(POINT_BINS))
    fig, axis = plt.subplots(figsize=(6.55, 3.2), layout="constrained")
    offsets = np.linspace(-0.15, 0.15, len(models))
    for offset, (_, model) in zip(offsets, models, strict=True):
        profile = model["profile"]
        counts = [model["strata"][key] for key in POINT_BINS]
        rates = np.array([group["rate"] for group in counts])
        bounds = np.array([group["figure_bootstrap_95"] for group in counts])
        axis.errorbar(x + offset, rates, yerr=np.maximum(0, [rates - bounds[:, 0], bounds[:, 1] - rates]),
                      marker="s" if model["seed"] == 2 else "o", markersize=5.5, capsize=3,
                      linestyle="-" if model["seed"] == 2 else "--", lw=1.15,
                      color=NAVY if profile == "medium" else AMBER,
                      alpha=1 if model["seed"] == 2 else 0.7,
                      label=f"{MODEL_NAMES[profile]}, {'sēkla' if latvian else 'seed'} {model['seed']}")
    labels = LV_POINT_LABELS if latvian else ("1 point", "2 points", "3+ points")
    sizes = [f"{holdout['strata'][key]['rows']:,}" for key in POINT_BINS]
    if latvian:
        sizes = [size.replace(",", " ") for size in sizes]
    axis.set_xticks(x, [f"{label}\n(n={size})" for label, size in zip(labels, sizes, strict=True)])
    axis.set_ylim(0, 1)
    axis.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    axis.set_ylabel("Precīza sakritība četros kandidātos" if latvian else "Exact match among four proposals")
    axis.set_xlabel("Punkti etalona konstrukcijā" if latvian else "Points in the supplied reference construction")
    axis.grid(axis="y", color="#E3E8EE")
    axis.legend(loc="upper right", fontsize=8, frameon=False, ncol=1)
    title = "Sakritība pēc etalona punktu skaita" if latvian else "Exact construction matching by reference point count"
    fig.savefig(output, metadata={"Title": title})
    plt.close(fig)


def chord_methods_chart(output):
    source = ROOT / "results/latvia-domains/completed/circles-combined.jsonl"
    record, = (r for r in map(json.loads, source.read_text().splitlines())
               if r["name"] == "latvia/school/1999-00_50/grade10/p4")
    proof = record["proof"].split("# Proof:", 1)[1].split("# Appendix:", 1)[0]
    rules = Counter(re.findall(r"^\d+\.\s*\|.*?=\((r\d+|AR)\b", proof, re.M))
    if sum(rules.values()) != 16:
        raise ValueError("Unexpected chord midpoint proof length")
    labels = ["Equal radii", "Isosceles triangle base angles", "Angle algebra", "Other geometric rules"]
    values = [rules.pop(code) for code in ("r72", "r13", "AR")] + [sum(rules.values())]
    fig, axis = plt.subplots(figsize=(6.3, 1.65), layout="constrained")
    bars = axis.barh(labels, values, height=0.56, color=[NAVY, NAVY, AMBER, GREY])
    axis.invert_yaxis()
    axis.set(xlim=(0, 7), xticks=range(7), xlabel="Number of steps")
    axis.bar_label(bars, padding=4)
    axis.grid(axis="x", color="#E0E6EA")
    axis.spines["left"].set_visible(False)
    axis.tick_params(axis="both", length=0)
    fig.savefig(output, metadata={"Title": "Methods in the 16-step chord midpoint route"})
    plt.close(fig)


def persistent_miss_chart(windows, output, *, latvian=False):
    coverage = windows["coverage_across_checkpoints"]
    counts = [coverage[key]["always_missed"] for key in POINT_BINS]
    sizes = [coverage[key]["rows"] for key in POINT_BINS]
    rates = np.asarray(counts) / sizes
    fig, axis = plt.subplots(figsize=(6.55, 2.45), layout="constrained")
    labels = LV_POINT_LABELS if latvian else ("1 point", "2 points", "3+ points")
    bars = axis.barh(labels, rates, color=NAVY, height=0.56)
    annotations = [f"{rate:.1%}  ({count:,}/{size:,})"
                   for rate, count, size in zip(rates, counts, sizes, strict=True)]
    if latvian:
        annotations = [label.replace(",", " ").replace(".", ",") for label in annotations]
    axis.bar_label(bars, labels=annotations, padding=6)
    axis.set_xlim(0, 0.63)
    axis.set_xticks(np.arange(0, 0.61, 0.1))
    axis.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    count = windows["completed_evaluations"]
    axis.set_xlabel(f"Nesakritība visos {count} kontrolpunktos" if latvian
                    else f"References missed by all {count} checkpoints")
    axis.invert_yaxis()
    axis.grid(axis="x", color="#E3E8EE")
    title = "Atkārtotas nesakritības pēc etalona punktu skaita" if latvian else "Persistent misses by reference point count"
    fig.savefig(output, metadata={"Title": title})
    plt.close(fig)


def scanner_coverage_chart(initial_path, current_path, replay_path, output):
    initial = json.loads(initial_path.read_bytes())["summary"]
    current_bytes = current_path.read_bytes()
    current = json.loads(current_bytes)["summary"]
    replay = json.loads(replay_path.read_bytes())
    if replay["report_sha256"] != sha256(current_bytes).hexdigest():
        raise ValueError("The replay did not use this scanner report.")
    first, second = (report["policies"]["deduction"] for report in (initial, current))
    verified = [first["verified_rows"], second["verified_rows"], replay["transcript_check_counts"]["verified"]]
    transcripts = [first["outcomes"]["transcript"], second["outcomes"]["transcript"]]
    if replay["matching_replays"] != transcripts[-1]:
        raise ValueError("The number of identical replays differs from the original transcripts.")
    transcripts.append(replay["matching_replays"])
    accepted = [initial["eligible_rows"], current["eligible_rows"], current["eligible_rows"]]
    current_total = current["eligible_rows"] + current["excluded_rows"]
    totals = [initial["eligible_rows"] + initial["excluded_rows"], current_total, current_total]
    bands = np.diff(np.asarray([[0] * 3, verified, transcripts, accepted, totals]), axis=0)
    labels = ("Original scanner", "Revised matcher and checker", "Same transcripts, expanded checker")
    colors = (NAVY, "#E3A85B", "#B6C5CE", "#E9EDF1")
    headings = ("Verified transcript", "Unchecked transcript", "Accepted, no transcript", "Excluded at validation")
    fig, axis = plt.subplots(figsize=(7.1, 2.64), layout="constrained")
    start = np.zeros(3)
    for band, color, title in zip(bands, colors, headings, strict=True):
        bars = axis.barh(labels, band, left=start, color=color, height=0.56, label=title)
        if title == headings[0]:
            axis.bar_label(bars, labels=[f"{count}" if count >= 7 else "" for count in band],
                           label_type="center", color="white", weight="bold")
            for index, count in enumerate(band):
                if count < 7:
                    axis.annotate(str(count), (int(count), index), xytext=(3, 0), textcoords="offset points",
                                  ha="left", va="center", weight="bold")
        else:
            axis.bar_label(bars, label_type="center")
        start += band
    axis.invert_yaxis()
    axis.yaxis.set_ticks_position("none")
    axis.spines["left"].set_visible(False)
    axis.set_xticks(np.arange(0, totals[-1] + 1, 20))
    axis.set_xlim(0, totals[-1])
    axis.set_xlabel("JGEXDiv encodings in given-point deduction")
    axis.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, fontsize=8, frameon=False)
    fig.savefig(output, metadata={"Title": "Scanner coverage on the external JGEXDiv dataset"})
    plt.close(fig)


def imo_correlation_chart(report, output):
    items = [item for edition in report["editions"] for item in edition["items"]]
    fig, axes = plt.subplots(1, 2, figsize=(7.8, 3.25), sharey=True, layout="constrained")
    styles = ((1, "First", NAVY, "o"), (2, "Middle", AMBER, "s"), (3, "Last", "#45715C", "^"))
    measures = (("Pearson", "other_day_correlation"), ("Spearman", "other_day_rank_correlation"))
    for axis, (measure, field) in zip(axes, measures, strict=True):
        for position, title, color, marker in styles:
            matched = [item for item in items if item["position"] == position]
            axis.scatter([item["difficulty_percent"] / 100 for item in matched], [item[field] for item in matched],
                         color=color, marker=marker, s=27, alpha=0.8, label=title)
        axis.set(xlim=(0, 1), ylim=(0, 0.80), title=measure)
        axis.xaxis.set_major_formatter(PercentFormatter(1))
        axis.grid(color="#E3E8EE")
    axes[0].set_ylabel("Correlation with other-day marks")
    axes[1].legend(title="Within-day position", frameon=False, loc="lower left", ncol=3, fontsize=8)
    fig.supxlabel("Difficulty (share of available marks lost)", fontsize=9)
    fig.savefig(output, metadata={"Title": "Difficulty and other-day score correlation in IMO 2020–2026"})
    plt.close(fig)


def reference_retrieval_chart(report, output):
    values = report["proposal_comparison"]
    fig, axis = plt.subplots(figsize=(6.55, 2.7), layout="constrained")
    labels = []
    for name, data, color, marker in (("Windows", values, NAVY, "o"),
                                      ("Archived Kaggle", values["archived_kaggle"], AMBER, "s")):
        for band, readable in (("one", "one point"), ("multiple", "multiple points")):
            effect = data["bands"][band]["effects"]["replace_fourth"]
            delta = effect["delta"] * 100
            lower, upper = [bound * 100 for bound in effect["fixed_checkpoint_figure_bootstrap_95"]]
            at = len(labels)
            labels.append(f"{name}, {readable}")
            axis.errorbar(delta, at, xerr=[[delta - lower], [upper - delta]], color=color, marker=marker, capsize=3)
            axis.annotate(f"{delta:+.1f}", (upper, at), xytext=(5, 0), textcoords="offset points", va="center")
    axis.set_yticks(range(len(labels)), labels)
    axis.invert_yaxis()
    axis.axvline(0, color="#9DA9B3", linewidth=1)
    axis.set_xlim(0, 23)
    axis.set_xlabel("Change in normalized matching (percentage points)")
    axis.grid(axis="x", color="#E3E8EE")
    fig.savefig(output, metadata={"Title": "Replacing the fourth beam rank with a retrieved training reference"})
    plt.close(fig)


def convex_hexagon_chart(report, output):
    vertices = {name: np.array([x, y]) for name, x, y in report["results"][0]["result"]["original_figure"]}
    center = np.mean(list(vertices.values()), axis=0)
    fig, axis = plt.subplots(figsize=(3.4, 4.1), layout="constrained")
    for edges, color in (("ab de", NAVY), ("bc ef", AMBER), ("cd fa", "#376A55")):
        for a, b in edges.split():
            axis.plot(*np.array([vertices[a], vertices[b]]).T, color=color, linewidth=2.3)
    for a, b in ("ae", "bd"):
        axis.plot(*np.array([vertices[a], vertices[b]]).T, color=GREY, linewidth=1.1, linestyle="--")
    for name, xy in vertices.items():
        offset = 12 * (xy - center) / np.linalg.norm(xy - center)
        axis.scatter(*xy, s=12, color="#182631", zorder=3)
        axis.annotate(name.upper(), xy, xytext=offset, textcoords="offset points", ha="center", va="center")
    axis.set_aspect("equal")
    axis.margins(0.20)
    axis.set_axis_off()
    fig.savefig(output)
    plt.close(fig)


def scores_chart(cohorts, output, *, latvian=False):
    imo = [group for group in cohorts if group["cohort"] == "IMO"]
    nnv = [group for group in cohorts if group["cohort"] == "NNV"]
    fig, axes = plt.subplots(1, 2, figsize=(6.55, 3.05), layout="constrained", sharex=True,
                             gridspec_kw={"width_ratios": [1.32, 1]})
    for i, group in enumerate(imo):
        levels = [item["mean"] for item in group["items"]]
        items = [item["number"] for item in group["items"]]
        axes[0].plot(levels, [i, i], color="#ACB9C1", lw=2, zorder=1)
        for value, item in zip(levels, items, strict=True):
            high = value == max(levels)
            axes[0].scatter(value, i, color=NAVY if high else AMBER, s=22, zorder=2)
            axes[0].annotate(f"{'U' if latvian else 'P'}{item}", (value, i), xytext=(5, 0), textcoords="offset points",
                             va="center", fontsize=7, color=GREY)
    axes[0].set_yticks(range(len(imo)), [group["label"].removeprefix("IMO ") for group in imo])
    axes[0].set_ylim(len(imo) - 0.4, -0.55)
    axes[0].set_title("Starptautiskā matemātikas olimpiāde" if latvian else "International Mathematical Olympiad",
                      loc="left", fontsize=9, weight="bold")
    for group in nnv:
        marker, color = ("o", NAVY) if group is nnv[0] else ("s", AMBER)
        label = group["label"].removeprefix("NNV ").capitalize()
        if latvian:
            label = label.replace("Homework", "Mājasdarbs")
        axes[1].plot([item["mean"] for item in group["items"]],
                     [item["number"] for item in group["items"]],
                     marker=marker, markersize=4, color=color, label=label)
    axes[1].set_yticks([1, 2, 3, 4], [f"{i}. uzdevums" if latvian else f"Problem {i}" for i in range(1, 5)])
    axes[1].set_ylim(4.35, 0.65)
    axes[1].set_title("Latvijas NNV mājasdarbi" if latvian else "Latvian NNV homework",
                      loc="left", fontsize=9, weight="bold")
    axes[1].legend(loc="upper left", fontsize=7.6, frameon=False)
    for axis in axes:
        axis.set_xlim(0, 7)
        axis.set_xticks([0, 1, 2, 3, 4, 5, 6, 7])
        axis.set_xlabel("Vidējie punkti no 7" if latvian else "Mean awarded score out of 7")
        axis.grid(axis="x", color="#E3E8EE")
    title = "Oficiālie ģeometrijas uzdevumu punkti" if latvian else "Within-cohort official geometry scores"
    fig.savefig(output, metadata={"Title": title})
    plt.close(fig)


def midpoint_chart(output):
    fig, axis = plt.subplots(figsize=(3.05, 2.15), layout="constrained")
    points = {"A": (0, 0), "B": (2, 0), "E": (0, 1.5), "D": (2, 0.85),
              "F": (1, 0), "C": (1, 1.175)}
    for left, right in (("A", "B"), ("A", "E"), ("B", "D"), ("E", "D")):
        x, y = zip(points[left], points[right])
        axis.plot(x, y, color=NAVY, lw=1.6)
    axis.plot([1, 1], [0, 1.175], color=AMBER, ls="--", lw=1.35)
    for name, (x, y) in points.items():
        axis.scatter(x, y, s=22, facecolor="white" if name == "F" else NAVY, edgecolor=NAVY, zorder=3)
        axis.annotate(name, (x, y), xytext=(3, -13 if name in "ABF" else 7),
                      textcoords="offset points", fontsize=9, weight="bold")
    axis.plot([0, .13, .13], [.13, .13, 0], color=NAVY, lw=0.8)
    axis.plot([2, 1.87, 1.87], [.13, .13, 0], color=NAVY, lw=0.8)
    axis.set_aspect("equal")
    axis.set(xlim=(-.17, 2.28), ylim=(-.22, 1.78))
    axis.axis("off")
    fig.savefig(output, metadata={"Title": "JGEX L058-9 midpoint construction"})
    plt.close(fig)


def proposal_budget_tables(budget, digest, output):
    windows = json.loads(budget.read_text(encoding="utf-8"))
    kaggle = json.loads(budget.with_name("kaggle-proposal-budget.json").read_text(encoding="utf-8"))
    if windows["test_sha256"] != digest or kaggle["test_sha256"] != digest:
        raise ValueError("The proposal-budget studies used a different held-out split")
    labels = {"reserve-size": "Small--Large A", "replicate-size": "Small--Large B",
              "small-swiglu": "Small--Medium SwiGLU", "medium-swiglu": "Medium--Medium SwiGLU",
              "swiglu-microbatch": "SwiGLU batch 2--8", "kaggle-seed": "Kaggle Medium--SwiGLU"}
    table, gains, misses, early_losses, candidate_losses = [], [], [], [], []
    for study in (windows, kaggle):
        if table:
            table.append(r"\midrule")
        for pair, strata in sorted(study["candidate_policies"].items(), key=lambda item: int(item[0].rsplit("-", 1)[1])):
            family, seed = pair.rsplit("-", 1)
            overall, multi = (strata[key] for key in ("all", "multiple"))
            left, right, split, union = (overall[key] for key in ("left_four", "right_four",
                                                                  "split_two_plus_two", "union_eight"))
            table.append(row(labels[family], seed, left, right, split, union, multi["split_two_plus_two"]))
            if study is windows:
                gains.append(split - max(left, right))
                misses.append(multi["n"] - multi["union_eight"])
                early_losses.append(split - overall["agreement_stop_hits"])
                compatible = windows["scanner_candidates"][pair]
                candidate_losses.append(max(compatible[arm]["total_distinct"] for arm in ("left_four", "right_four"))
                                        - compatible["split_two_plus_two"]["total_distinct"])
    save_table(output, "proposal-budget-table", table)
    if not gains:
        raise ValueError("The proposal-budget study has no completed Windows pairs")
    return {"NWindowsBudgetPairs": len(gains), "NWindowsBudgetWins": sum(gain > 0 for gain in gains),
            "WindowsBudgetGainMin": min(gains), "WindowsBudgetGainMax": max(gains),
            "WindowsBudgetJointMissMin": min(misses), "WindowsBudgetJointMissMax": max(misses),
            "AgreementLossMin": min(early_losses), "AgreementLossMax": max(early_losses),
            "NWindowsScannerCandidateLosses": sum(loss > 0 for loss in candidate_losses)}


def training_budget_table(path, digest, output):
    evidence = json.loads(path.read_text(encoding="utf-8"))
    if evidence["test_sha256"] != digest:
        raise ValueError("The training budgets used a different held-out split")
    table = []
    for pair in evidence["paired_training_budgets"]:
        for key, label in (("all", "All"), ("multiple", "2+ points")):
            data = pair["outcomes"][key]
            short, long = data["hits"]["3000"], data["hits"]["10000"]
            low, high = map(percent, data["figure_bootstrap_95"])
            table.append(row(pair["seed"], label, short["medium"], short["medium-gated"],
                             long["medium"], long["medium-gated"],
                             percent(data["architecture_difference_short_minus_long"]), f"[{low}, {high}]"))
    save_table(output, "training-budget-table", table)


def build(analysis, output, proposal_budget=PROPOSAL_BUDGET):
    data = json.loads(analysis.read_text(encoding="utf-8"))
    holdout = data["holdout"]
    output.mkdir(parents=True, exist_ok=True)
    construction_chart(holdout, output / "construction-difficulty.pdf")
    scores_chart(data["scores"]["cohorts"], output / "human-difficulty.pdf")
    midpoint_chart(output / "midpoint-example.pdf")
    chord_methods_chart(output / "chord-methods.pdf")
    batch = analysis.parent.parent / "dec17" / "windows-batch.json"
    if batch.is_file():
        windows_batch = json.loads(batch.read_text(encoding="utf-8"))
        if windows_batch["split"]["sha256"]["test"] != data["split"]["sha256"]["test"]:
            raise ValueError("Windows batch and paper analysis use different test splits")
        persistent_miss_chart(windows_batch, output / "windows-persistent-misses.pdf")

    def rates(model, keys):
        counts = []
        for key in keys:
            result = model["strata"][key]
            n = holdout["strata"][key]["rows"]
            counts.append(f"{result['hits']:,}/{n:,} ({percent(result['rate'])})")
        return counts

    save_table(output, "construction-table", [
        row(MODEL_NAMES[model["profile"]], model["seed"], *rates(model, ("all", *POINT_BINS)))
        for model in holdout["models"].values()
    ])
    save_table(output, "prompt-table", [
        row(MODEL_NAMES[model["profile"]], model["seed"], *rates(
            model, ("short_one", "long_one", "short_multiple", "long_multiple")))
        for model in holdout["models"].values()
    ])
    table = []
    for seed, pair in holdout["matched_medium_pairs"].items():
        for stratum, label in (("all", "All"), ("one", "1 point"), ("multiple", "2+ points")):
            result = pair[stratum]
            low, high = (percent(v) for v in result["figure_bootstrap_95"])
            table.append(row(seed, label, result["both"], result["plain_only"], result["gated_only"],
                             result["neither"], percent(result["gated_minus_plain_rate"]), f"[{low}, {high}]"))
    save_table(output, "matched-table", table)
    save_table(output, "human-table", [
        row(group["label"], group["participants"], ", ".join(str(item["number"]) for item in group["items"]),
            " / ".join(f"{item['mean']:.2f}" for item in group["items"]),
            ", ".join("/".join(map(str, item["depth"])) for item in group["items"]))
        for group in data["scores"]["cohorts"]
    ])
    archive = data["archive"]
    split = data["split"]
    macros = {"NTrain": split["rows"]["train"], "NValidation": split["rows"]["val"], "NTest": split["rows"]["test"],
              "NTestFigures": split["unique_figures"]["test"], "NArchive": archive["entries"],
              "NGoals": archive["goal_submissions"], "NCircle": archive["eligible_circle_entries"],
              "PromptCutoff": holdout["short_prompt_max"],
              "ConstructionShortCount": holdout["strata"]["short"]["rows"],
              "ConstructionLongCount": holdout["strata"]["long"]["rows"]}
    if "scanner_budgets" in data:
        budget_rows = []
        for arm in ("15s", "60s"):
            for cohort, item in data["scanner_budgets"][arm]["outcomes"].items():
                c = item["encoding_outcomes"]
                budget_rows.append(row(cohort, arm.replace("s", " s"), sum(c.values()),
                                       c.get("transcript", 0), item["verified_encodings"],
                                       c.get("resource_limit", 0), c.get("invalid_input", 0),
                                       sum(c.values()) - sum(c.get(key, 0) for key in ("transcript", "resource_limit", "invalid_input"))))
        save_table(output, "budget-table", budget_rows)
    windows_path = analysis.with_name("windows-paired.json")
    if windows_path.is_file():
        windows = json.loads(windows_path.read_text(encoding="utf-8"))
        if windows["test_sha256"] != data["split"]["sha256"]["test"]:
            raise ValueError("Windows evidence and paper analysis use different test splits")
        window_rows = []
        for pair in windows["pairs"]:
            left, right = pair["left"], pair["right"]
            if left["profile"] == right["profile"]:
                label = f"Microbatch {left['microbatch']} vs. {right['microbatch']}"
            else:
                label = f"{MODEL_NAMES[left['profile']]} vs. {MODEL_NAMES[right['profile']]}"
            all_rows, multiple = (pair["strata"][key] for key in ("all", "multiple"))
            low, high = map(percent, all_rows["figure_bootstrap_95"])
            window_rows.append(row(label, left["seed"], f"{left['training_steps']:,}",
                                   all_rows["left_hits"], all_rows["right_hits"],
                                   percent(all_rows["right_minus_left_rate"]), f"[{low}, {high}]",
                                   f"{multiple['left_hits']} / {multiple['right_hits']}"))
        save_table(output, "windows-table", window_rows)
    training = proposal_budget.with_name("training-budget.json")
    flags = [r"\newif\ifbudgetresults", r"\newif\ifsecondseed",
             r"\newif\ifwindowsresults", r"\newif\iftrainingbudget",
             r"\budgetresultstrue" if "scanner_budgets" in data else r"\budgetresultsfalse",
             r"\secondseedtrue" if "11" in holdout["matched_medium_pairs"] else r"\secondseedfalse",
             r"\windowsresultstrue" if windows_path.is_file() else r"\windowsresultsfalse",
             r"\trainingbudgettrue" if training.is_file() else r"\trainingbudgetfalse"]
    macros.update(proposal_budget_tables(proposal_budget, split["sha256"]["test"], output))
    if training.is_file():
        training_budget_table(training, split["sha256"]["test"], output)
    save_table(output, "numbers", [*(f"\\newcommand{{\\{key}}}{{{value:,}}}" for key, value in macros.items()), *flags])


def build_latvian(analysis, output):
    data = json.loads(analysis.read_text(encoding="utf-8"))
    batch = analysis.parent.parent / "dec17" / "windows-batch.json"
    windows = json.loads(batch.read_text(encoding="utf-8"))
    if windows["split"]["sha256"]["test"] != data["split"]["sha256"]["test"]:
        raise ValueError("Windows batch and paper analysis use different test splits")

    output.mkdir(parents=True, exist_ok=True)
    construction_chart(data["holdout"], output / "construction-difficulty.pdf", latvian=True)
    scores_chart(data["scores"]["cohorts"], output / "human-difficulty.pdf", latvian=True)
    persistent_miss_chart(windows, output / "windows-persistent-misses.pdf", latvian=True)

    labels = {
        " & All & ": " & Visi & ",
        " & 1 point & ": " & 1 punkts & ",
        " & 2+ points & ": " & 2+ punkti & ",
        "NNV homework": "NNV mājasdarbs",
        "Microbatch": "Mikrogrupa",
        " vs. ": " pret ",
        "SwiGLU batch": "SwiGLU mikrogrupa",
    }
    tables = ("budget", "construction", "human", "matched", "prompt", "proposal-budget", "training-budget", "windows")
    for name in ("numbers.tex", *(f"{table}-table.tex" for table in tables)):
        text = (OUTPUT / name).read_text(encoding="utf-8")
        for original, translation in labels.items():
            text = text.replace(original, translation)
        text = re.sub(r"(?<=\d),(?=\d{3}\b)", r"\\,", text)
        text = re.sub(r"(?<=\d)\.(?=\d)", ",", text)
        text = re.sub(r"\[(-?\d+,\d+), (-?\d+,\d+)\]", r"[\1; \2]", text)
        (output / name).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analysis", type=Path, default=ANALYSIS)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--proposal-budget", type=Path, default=PROPOSAL_BUDGET)
    supplemental = parser.add_mutually_exclusive_group()
    supplemental.add_argument("--scanner-coverage-only", action="store_true", help="draw the external scanner coverage figure")
    supplemental.add_argument("--imo-correlation-only", action="store_true", help="draw the IMO correlation figure")
    supplemental.add_argument("--reference-retrieval-only", action="store_true", help="draw the reference retrieval comparison")
    supplemental.add_argument("--convex-hexagon-only", action="store_true", help="draw the verified convex hexagon example")
    supplemental.add_argument("--latvian", action="store_true", help="build the Latvian paper's figures and tables")
    options = parser.parse_args()
    options.output = options.output or (LATVIAN_OUTPUT if options.latvian else OUTPUT)
    if options.scanner_coverage_only:
        base = ROOT / "results/difficulty"
        scanner_coverage_chart(base / "dec17/jgexdiv.json", base / "dec17-evening/jgexdiv-current.json",
                               base / "dec17-evening/jgexdiv-expanded-verifier.json",
                               options.output / "scanner-coverage.pdf")
    elif options.imo_correlation_only:
        source = ROOT / "results/difficulty/dec17-evening/imo-other-day-correlation.json"
        imo_correlation_chart(json.loads(source.read_text()), options.output / "imo-other-day-correlation.pdf")
    elif options.reference_retrieval_only:
        source = ROOT / "results/difficulty/dec17-evening/training-neighbor-difficulty.json"
        reference_retrieval_chart(json.loads(source.read_text()), options.output / "reference-retrieval.pdf")
    elif options.convex_hexagon_only:
        source = ROOT / "results/difficulty/dec17-evening/convex-hexagon-demo.json"
        convex_hexagon_chart(json.loads(source.read_text()), options.output / "convex-hexagon-demo.pdf")
    elif options.latvian:
        build_latvian(options.analysis, options.output)
    else:
        build(options.analysis, options.output, options.proposal_budget)
