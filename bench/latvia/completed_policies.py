"""Compare original policy wins by problem ID after all 18 scan configurations finish."""
from collections import Counter
import json

from bench.latvia.domain_results import POLICIES
from bench.latvia.finalize import category
from bench.latvia.paired_ar import records

RULES = {"full": "Full", "no_similarity": "Without similarity", "circles": "Circle rules"}


def analyze(folder, summary, expected_problems):
    inputs = json.loads((folder / "original-inputs.json").read_text())
    names = set(inputs["problems"])
    if inputs["problems"] != expected_problems or summary["problems"] != len(names):
        raise ValueError("Complete and published studies have different problem texts")
    settings = [domain + suffix for domain in RULES for suffix in ("", "_no_ar")]
    configs = {setting + "-" + policy for setting in settings for policy in POLICIES}
    if set(summary["configurations"]) != configs or summary["runs"] != len(configs) * len(names):
        raise ValueError("Missing configurations from the paired search comparison")
    comparisons = {}
    all_wins = set()
    for setting in settings:
        winners = {}
        added = set()
        for policy in POLICIES:
            config = setting + "-" + policy
            rows = records(folder / (config + ".jsonl"), config)
            if set(rows) != names:
                raise ValueError(f"Unexpected original problem IDs in {config}")
            counts = Counter(category(row) for row in rows.values())
            if counts != Counter(summary["configurations"][config]["baseline"]):
                raise ValueError(f"Original outcomes differ from the completed summary for {config}")
            proved = {n for n, row in rows.items() if row["solved"]}
            winners[policy] = proved
            added.update(n for n in proved if rows[n]["aux"])
        deduction = winners["deduction"]
        union = set.union(*winners.values())
        gains = union - deduction
        all_wins.update(union)
        comparisons[setting] = {
            "deduction": sorted(deduction), "any_policy": sorted(union),
            "all_policies": sorted(set.intersection(*winners.values())),
            "beyond_deduction": sorted(gains), "with_added_point": sorted(gains & added),
            "combined_only": sorted(winners["combined"] - deduction - winners["heuristics"]),
        }
    if len(all_wins) != summary["proved_by_any"]:
        raise ValueError("The union of the matched problem IDs differs from the reported total")
    return comparisons


def retry_coverage(folder, summary, comparisons):
    originals = {name for group in comparisons.values() for name in group["any_policy"]}
    rows = [json.loads(line) for line in (folder / "retries.jsonl").read_text().splitlines()]
    keys = {(row["config"], row["name"]) for row in rows}
    if len(keys) != len(rows) or len(rows) != summary["retried"]:
        raise ValueError("Incomplete or duplicate retry evidence")
    counts = Counter((row["config"], category(row)) for row in rows)
    expected = Counter({(config, outcome): n for config, group in summary["configurations"].items()
                        for outcome, n in group["retries"].items()})
    if counts != expected:
        raise ValueError("Retry outcomes differ from the completed summary")
    proved = [row["name"] for row in rows if row["solved"]]
    return {"runs": len(rows), "proved_runs": len(proved), "additional_problems": sorted(set(proved) - originals),
            "original_problems": len(originals), "across_versions": len(originals.union(proved))}


def render_policy_chart(cases):
    """Compare the same eligible entries in every domain and proposal policy."""
    labels = {"full": "Visi likumi", "no_similarity": "Ierobežota līdzība", "circles": "Riņķa līniju likumi"}
    policies = ("deduction", "heuristics", "combined")
    eligible = [row for row in cases if not row.get("invalid_input")]

    def wins(domain):
        return [sum(row["runs"][f"{domain}-{policy}"]["outcome"] == "proved" for row in eligible)
                for policy in policies]

    controls = []
    for domain, title in labels.items():
        on = ",".join(map(str, wins(domain)))
        off = ",".join(map(str, wins(domain + "_no_ar")))
        active = "true" if domain == "circles" else "false"
        controls.append(f'<button type="button" aria-pressed="{active}" data-rules="{domain}" '
                        f'data-on="{on}" data-off="{off}">{title}</button>')
    maximum = max(1, *(max(wins(domain + suffix)) for domain in labels for suffix in ("", "_no_ar")))
    rows = []
    for label, count in zip(("Tikai dotie punkti", "Ieprogrammēti palīgpunkti", "Modelis un ieprogrammēti palīgpunkti"), wins("circles")):
        rows.append(f'<li><span>{label}</span><div class="track" aria-hidden="true">'
                    f'<i style="width:{100*count/maximum:g}%"></i></div><strong>{count}</strong></li>')
    return (
        '<div class="experiment" id="policy-chart">'
        '<div class="chart-settings" hidden><div class="rule-choices" role="group" aria-label="Atļautie likumi">'
        + "".join(controls) + '</div><label class="ar-switch"><input type="checkbox" checked id="chart-ar">'
        'Algebriskie pārveidojumi</label></div><div class="chart-layout"><div class="chart" '
        f'data-maximum="{maximum}"><h3 id="chart-title">Riņķa līniju likumi · ar algebru</h3>'
        f'<p>Ieraksti ar risinājuma soļiem no {len(eligible)} vērtētajiem katrā variantā</p><ul>'
        + "".join(rows) + f'</ul><div class="axis" aria-hidden="true"><span><i>0</i><i>{maximum/2:g}</i>'
        f'<i>{maximum}</i></span></div></div><div class="chart-reading" aria-live="polite" aria-atomic="true">'
        '<h3 id="chart-headline">Divas konstrukcijas palīdzēja turpināt pierādījumu</h3>'
        '<p id="chart-reading">Ieprogrammētais paņēmiens vienā uzdevumā atrada apvilktās riņķa līnijas centru. Citā '
        'modelis ieteica viduspunktu. Iedodot katru punktu risinātājam, atkārtojās atbilstošais pierādījums.</p>'
        '<a href="#circle-point-replays">Apskatīt mēģinājumus</a></div></div></div>'
    )
