"""Draw training comparisons and construction difficulty from saved fleet reports."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, ScalarFormatter

from bench.difficulty_fleet_followup import load


LABELS = {
    ("large-m8-k6", "large-m8-k10"): "Large, 6k to 10k updates",
    ("medium-gated-m4-k6", "medium-gated-m4-k10"): "Medium SwiGLU, 6k to 10k",
    ("medium-m4-k10", "medium-gated-m4-k10"): "Medium to SwiGLU, m4",
    ("medium-m8-k10", "medium-gated-m8-k10"): "Medium to SwiGLU, m8",
    ("small-m4-k10", "medium-gated-m4-k10"): "Small to Medium SwiGLU",
    ("small-m4-k10", "small-m8-k10"): "Small, microbatch 4 to 8",
}
COLORS = {"one": "#24618A", "multiple": "#A34D1B"}


def training_chart(axis, report):
    studies = {tuple(row["arms"]): row for row in report["comparisons"]
               if row["phase"] == "dec17" and row["complete_pairs"]}
    labels = []
    for i, (names, label) in enumerate(LABELS.items()):
        row = studies[names]
        effect = row["strata"]["multiple"]
        rate = 100 * effect["delta"]
        lower, upper = [100 * value for value in effect["crossed_seed_figure_bootstrap_95"]]
        axis.errorbar(rate, i, xerr=[[rate - lower], [upper - rate]], fmt="o", color="#24618A",
                      linewidth=1.5, capsize=3, markersize=5)
        labels.append(f"{label} ({row['complete_pairs']})")
    axis.set_yticks(range(len(labels)), labels)
    axis.invert_yaxis()
    axis.axvline(0, color="#7c8591", linewidth=0.9)
    axis.grid(axis="x", color="#E2E8EF")
    axis.set_xlabel("Change in multi-point matching (percentage points)")
    axis.set_title("Matched Windows recipes", loc="left", weight="semibold")


def persistence_chart(axis, report):
    rows = {row["recipe"]: row for row in report["recipes"] if row["phase"] == "dec17" and
            tuple(row["contrast"]) in (("medium-m4-k10", "medium-gated-m4-k10"), ("small-m4-k10", "small-m8-k10"))}
    for name, label, style in (("medium-m4-k10", "Medium", "-"), ("small-m8-k10", "Small", "--")):
        row = rows[name]
        for band, band_label in (("one", "one point"), ("multiple", "multiple points")):
            data = row["bands"][band]["expected_fraction_missed"]
            x = [int(value) for value in data]
            axis.plot(x, [100 * value for value in data.values()], style, color=COLORS[band],
                      linewidth=1.8, marker="o", markersize=2.8, label=f"{label}, {band_label}")
    axis.set_xscale("log", base=2)
    axis.xaxis.set_major_locator(FixedLocator([1, 2, 4, 8, 16, 32, 64]))
    axis.xaxis.set_major_formatter(ScalarFormatter())
    axis.set_ylim(0, 100)
    axis.grid(color="#E2E8EF")
    axis.set_ylabel("References still unmatched (%)")
    axis.set_xlabel("Distinct sampled checkpoints per recipe")
    axis.set_title("Persistence across seeds", loc="left", weight="semibold")
    axis.legend(frameon=False, loc="upper right", fontsize=8)


def render(replication, persistence, output):
    plt.rcParams.update({"font.size": 9, "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.axisbelow": True, "text.color": "#182631", "axes.labelcolor": "#25333F"})
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 3.6), layout="constrained")
    training_chart(axes[0], replication)
    persistence_chart(axes[1], persistence)
    fig.savefig(output, metadata={"Title": "Training recipe effects and reference difficulty in ZPD"})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replication", type=Path)
    parser.add_argument("persistence", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(load(args.replication), load(args.persistence), args.output)
