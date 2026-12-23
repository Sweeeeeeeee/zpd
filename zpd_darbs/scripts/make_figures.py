"""Atjauno ZPD izmantotos skaitļus un apmācības attēlu no mērījumu arhīva."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from bench.imo_student_scores import compare  # noqa: E402
RES = ROOT / "results"
OUT = Path(__file__).resolve().parents[1]
FIG = OUT / "figures"
TRAINING_LOGS = {
    "mini": RES / "transformer/mini_train_log.jsonl",
    "mini_long": RES / "transformer/mini_long_train_log.jsonl",
    "mid": RES / "transformer/mid_train_log.jsonl",
    "small": RES / "local-cpu/small-training.jsonl",
}

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "Nimbus Roman", "DejaVu Serif"],
    "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#444444", "axes.grid": True, "grid.color": "#dddddd", "grid.linewidth": 0.6,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.03,
    "svg.hashsalt": "zpd-apmaciba",
})


def lv(x: float, digits: int = 1) -> str:
    """Skaitlis ar komatu: 2.5 -> 2,5."""
    return f"{x:.{digits}f}".replace(".", ",")


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def format_step(value: float, _) -> str:
    return f"{value:,.0f}".replace(",", " ")


def measured_values() -> None:
    result = json.loads((RES / "local-cpu/summary.json").read_text())["proofs"]["jgex_ag_231"]
    start = next(row for row in load_jsonl(TRAINING_LOGS["small"]) if row["event"] == "start")
    training_count = f"{start['train']:,}".replace(",", r"\,")
    values = {"jgexSolved": result["baseline"], "jgexBest": result["union"], "trainExamples": training_count}
    (FIG / "merijumi.tex").write_text("".join(
        rf"\newcommand{{\{name}}}{{{value}}}" + "\n" for name, value in values.items()
    ))


def difficulty_figure() -> None:
    """Draw each pair on the official seven-point scale; mark deduction separately."""
    editions = compare(RES / "local-cpu/imo")["editions"]
    fig, ax = plt.subplots(figsize=(6.15, 2.85), layout="constrained")
    for y, edition in enumerate(editions):
        items = edition["items"]
        means = [item["total"] / edition["contestants"] for item in items]
        ax.hlines(y, min(means), max(means), color="#a8b3b0", lw=1.5)
        for item, mean in zip(items, means):
            proved = item["outcome"] == "proved"
            ax.plot(mean, y, "o" if proved else "s", ms=6.5,
                    color="#12564e" if proved else "#454545", mfc="#12564e" if proved else "white")
            ax.annotate(f"{item['number']}.", (mean, y), xytext=(0, 6),
                        textcoords="offset points", ha="center", fontsize=9)
    ax.set(yticks=range(len(editions)), yticklabels=[str(e["year"]) for e in editions],
           xlim=(-0.1, 7.1), xticks=range(8), ylim=(len(editions) - 0.6, -0.75),
           xlabel="Dalībnieku vidējais punktu skaits (no 7)")
    ax.plot([], [], "o", ms=6.5, color="#12564e", label="Yuclid atrada izvedumu")
    ax.plot([], [], "s", ms=6.5, mec="#454545", mfc="white", label="Izvedumu neatrada")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncols=2, frameon=False)
    ax.grid(axis="y", visible=False)
    ax.set_axisbelow(True)
    fig.savefig(RES / "local-cpu/imo/imo_grutiba.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def budget_difficulty_figure() -> None:
    """Draw the paired Small budget effect for each independent difficulty band."""
    data = RES / "difficulty/dec23"
    report = json.loads((data / "small-budget-difficulty.json").read_text())
    tiers = ("zero", "up_to_third", "up_to_two_thirds", "over_two_thirds")
    rows = [report["difficulty_bands"][f"multiple/{tier}"] for tier in tiers]
    ticks = ("0", "(0, 1/3]", "(1/3, 2/3]", "(2/3, 1]")
    for language, title, xlabel, band_label in (
        ("lv", "Ilgākas Small apmācības ieguvums atšķīrās pēc parauga grūtības",
         "Sakritības izmaiņa no 6000 līdz 10 000 atjauninājumiem (procentpunkti)\n95% intervāli",
         "Sakritības biežums atsevišķos Medium modeļos"),
        ("en", "Longer Small training helped most on references already matched",
         "Matching change from 6,000 to 10,000 updates (percentage points)\n95% intervals",
         "Match frequency in separate Medium models"),
    ):
        figure, axis = plt.subplots(figsize=(7.1, 2.85), layout="constrained")
        for index, row in enumerate(rows):
            low, high = row["crossed_seed_figure_bootstrap_95"]
            change = 100 * row["delta"]
            color = "#545968" if low <= 0 <= high else "#12564e"
            axis.errorbar(change, index, xerr=[[change - 100 * low], [100 * high - change]],
                          fmt="o", capsize=3, color=color, markersize=5)
        axis.axvline(0, color="#545968", lw=1, linestyle="--")
        axis.set(xlim=(-2, 31), ylim=(3.55, -0.55), xlabel=xlabel,
                 yticks=range(len(rows)), yticklabels=[f"{label}  (n={row['rows']})"
                                                      for label, row in zip(ticks, rows, strict=True)])
        axis.set_title(band_label, loc="left")
        figure.suptitle(title, fontweight="bold")
        axis.grid(axis="y", visible=False)
        axis.set_axisbelow(True)
        figure.savefig(data / f"small-budget-difficulty-{language}.pdf", metadata={"CreationDate": None})
        plt.close(figure)


def training_figure() -> None:
    fig, (overview, detail) = plt.subplots(
        1, 2, figsize=(7.1, 3.05), layout="constrained",
        gridspec_kw={"width_ratios": [1.05, 1]},
    )
    small_log = load_jsonl(TRAINING_LOGS["small"])
    final = json.loads((RES / "local-cpu/small-final.json").read_text())
    validation = [row for row in small_log if row["event"] == "eval"]
    last = validation[-1]
    best = min(validation, key=lambda row: row["val_loss"])
    if (last["step"] != final["training_steps"] or best["step"] != final["step"]
            or best["val_loss"] != final["best_val_loss"]):
        raise ValueError("Apmācības žurnāls un gala kopsavilkums atšķiras")
    repeat = json.loads((RES / "proposers/local-cpu/validation-repeat/summary.json").read_text())
    intermediate = repeat["checkpoint_audit"]["models"]["small-6300"]
    end = last["step"]
    zoom_start = end - 5000
    green, brown = "#11594f", "#825535"

    styles = {"mini": ("#535968", ":", "s"), "mini_long": ("#9b542b", "--", "^"),
              "mid": ("#49618d", "-.", "D"), "small": (green, "-", "o")}
    for model, (color, line, mark) in styles.items():
        rows = [r for r in load_jsonl(TRAINING_LOGS[model]) if r["event"] == "eval"]
        end_row = rows[-1]
        overview.plot([r["step"] for r in rows], [r["val_loss"] for r in rows],
                      color=color, linestyle=line, lw=1.4, marker=mark,
                      markersize=2.2, label=model)
        overview.plot(end_row["step"], end_row["val_loss"], marker=mark, ms=5, color=color)
    mid_step, mid_loss = intermediate["step"], intermediate["validation_loss"]
    overview.plot(mid_step, mid_loss, "o", ms=5, mfc="white", mec=green, zorder=3)
    overview.annotate("6 300", (mid_step, mid_loss), xytext=(-10, -14),
                      textcoords="offset points", color=green, fontsize=8)
    overview.axvspan(zoom_start, end, color=green, alpha=0.075, linewidth=0)
    overview.plot(end, last["val_loss"], "o", color=green, ms=5)
    overview.annotate("20 000", (end, last["val_loss"]), xytext=(-2, 9),
                      textcoords="offset points", ha="right", fontsize=9, color=green)
    overview.legend(loc="upper right", ncols=1, frameon=False, handlelength=2.2, fontsize=9)
    overview.set(title="Četru apmācību validācijas zudums", ylabel="Vidējais zudums uz tokenu",
                 xlim=(0, end + 500), ylim=(0, 1.25), xticks=[0, 5000, 10000, 15000, end])
    overview.yaxis.set_major_formatter(FuncFormatter(lambda value, _: lv(value).rstrip("0").rstrip(",") or "0"))

    last_values = [r for r in validation if r["step"] >= zoom_start]
    batches = [r for r in small_log if r["event"] == "train" and r["step"] >= zoom_start]
    detail.plot([r["step"] for r in batches], [r["loss_avg"] for r in batches],
                color=brown, lw=0.9, alpha=0.85)
    detail.plot([r["step"] for r in last_values], [r["val_loss"] for r in last_values],
                "o-", ms=3.0, lw=1.6, color=green)
    detail.axvline(end, color="#666666", lw=0.8, ls="--", zorder=0)
    for label, loss, color in [("Validācija", last["val_loss"], green),
                               ("Apmācība", batches[-1]["loss_avg"], brown)]:
        detail.plot(end, loss, "o", ms=4, color=color)
        detail.annotate(f"{label}\n{lv(loss, 4)}", (end, loss), xytext=(5, 0),
                        textcoords="offset points", va="center", color=color, fontsize=9)
    detail.set(title="small: pēdējie 5 000 soļi", xlim=(zoom_start - 200, end + 1700),
               ylim=(0.113, 0.185), xticks=[zoom_start, 17500, end],
               yticks=[0.12, 0.14, 0.16, 0.18])
    detail.annotate("Beigas", (end, 0.181), xytext=(5, 0), textcoords="offset points",
                    va="center", color="#444444", fontsize=9)
    detail.yaxis.set_major_formatter(FuncFormatter(lambda value, _: lv(value, 2)))
    for ax in (overview, detail):
        ax.set_xlabel("Apmācības solis")
        ax.xaxis.set_major_formatter(FuncFormatter(format_step))
        ax.grid(axis="x", visible=False)
        ax.set_axisbelow(True)
    fig.savefig(FIG / "training_loss.pdf", metadata={"CreationDate": None})
    fig.savefig(FIG / "training_loss.svg", metadata={"Date": None})
    plt.close(fig)


def scheduled_rate(step: int, config: dict) -> float:
    """Rekonstruē geo_lm.train.lr_at grafiku bez PyTorch atkarības."""
    peak, floor = config["lr"], config["min_lr"]
    warmup = config["warmup_steps"]
    if step < warmup:
        return peak * (step + 1) / warmup
    phase = min(1.0, (step - warmup) / max(1, config["max_steps"] - warmup))
    return floor + 0.5 * (peak - floor) * (1 + math.cos(math.pi * phase))


def verify_learning_rates() -> None:
    for model, log_path in TRAINING_LOGS.items():
        config_path = (
            ROOT / "geo-lm/configs/train_small.json" if model == "small"
            else ROOT / f"geo-lm/runs/{model}/config.json"
        )
        config = json.loads(config_path.read_text())
        train = [row for row in load_jsonl(log_path) if row["event"] == "train"]
        end = config["max_steps"]
        if train[-1]["step"] != end or any(
            not math.isclose(scheduled_rate(row["step"], config), row["lr"], rel_tol=1e-12)
            for row in train
        ):
            raise ValueError(f"{model} mācīšanās ātruma grafiks atšķiras no žurnāla")


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    verify_learning_rates()
    measured_values()
    difficulty_figure()
    budget_difficulty_figure()
    training_figure()
