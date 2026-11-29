"""Apply the preselected rule omission to persistent timeouts at the original 600-second budget."""
import argparse
from collections import Counter
from copy import deepcopy
import os
from pathlib import Path
import time

import persistent_timeouts as profiles
from native_rule_replay import TRANSFER
from original_budget_pairs import OUTPUT as BUDGET
from original_input_stages import cases, classify
from python_midpoint_control import DOMAIN, digest, frozen_solver, read, write

OUTPUT = DOMAIN / "persistent-long-omissions"
CPUS = (1, 3, 9)


def run(lane, checkout):
    budget = BUDGET / "summary.json"
    cohort = {name: row["arms"]["1-600"] for name, row in read(budget)["cases"].items()
              if row["arms"]["1-600"]["stage"] == "deduction" and row["arms"]["1-600"]["outcome"] == "wall_time_limit"}
    original = {name: (text, entry) for name, text, entry in cases()}
    if checkout:
        os.sched_setaffinity(0, {CPUS[lane]})
        os.setpriority(os.PRIO_PROCESS, 0, 10)
        source_config, solve = frozen_solver(checkout, "original", dict(read(TRANSFER), cpu_affinity=[CPUS[lane]]))
        config = deepcopy(source_config)
        config["budget"]["time_s"] = 600
    fingerprints = dict(driver=digest(Path(__file__)), profile_driver=digest(profiles.DRIVER),
                        protocol=digest(OUTPUT/"protocol.md"), plan=digest(TRANSFER), budget=digest(budget))
    rows = {}
    for index, (name, old) in enumerate(sorted(cohort.items())):
        if lane is not None and index % len(CPUS) != lane:
            continue
        profile = profiles.OUTPUT/"records"/name/"profile.json"
        deadline = time.monotonic() + 2400
        while checkout and not profile.is_file() and time.monotonic() < deadline:
            time.sleep(4)
        obj = read(profile)
        text, entry = original[name]
        if (digest(BUDGET/"records"/name/"1-600.json") != old["sha256"]
                or obj["inputs"]["original_sha256"] != entry["formalization_sha256"]
                or obj["inputs"]["driver"] != fingerprints["profile_driver"]
                or obj["inputs"]["name"] != name or obj["inputs"]["source_arm"] != old["sha256"]):
            raise ValueError(f"Reference changed for {name}")
        rule = profiles.select_rule(obj["samples"])
        arms = {}
        if rule:
            for key, mode in (("omitted", "omit-"+rule), ("repeat-omitted","omit-"+rule), ("repeat-full","full")):
                if key != "omitted" and not arms["omitted"]["solved"]:
                    break
                path = OUTPUT/"records"/name/(key+".json")
                inputs = dict(**fingerprints,name=name,profile_sha256=digest(profile),reference_sha256=old["sha256"],
                              original_sha256=entry["formalization_sha256"],cpu=CPUS[index%len(CPUS)],arm=mode,seconds=600)
                if checkout and not path.is_file():
                    write(path, dict(inputs=inputs,**profiles.measure(mode, checkout, text, config, solve)))
                trial=read(path)
                if trial["inputs"] != inputs or trial["result"]["solved"] != bool(trial["result"]["proof"]):
                    raise ValueError(f"Invalid measurement at {path}")
                outcome, stage=classify(trial)
                arms[key]=dict(solved=trial["result"]["solved"],outcome=outcome,stage=stage,sha256=digest(path),
                               goal_reached=any(e.get("goal_check") for e in trial["events"]))
                print(name, key, arms[key],flush=True)
        rows[name]=dict(rule=rule, arms=arms, reproduced=bool(arms.get("repeat-omitted",{}).get("solved")
                       and not arms.get("repeat-full",{}).get("solved",True)))
    if lane is not None:
        return
    totals=Counter(arm["arms"]["omitted"]["outcome"] for arm in rows.values() if arm["arms"])
    write(OUTPUT/"summary.json",dict(inputs=fingerprints, cases=rows, outcomes=dict(totals)))
    lines=["# Single-rule omissions at 600 seconds", "",
           f"All {len(rows)} figures timed out during deduction in the earlier 600-second full-rule arm. On {sum(bool(r['arms']) for r in rows.values())} figures a rule met the predeclared sampling threshold. A fresh worker omitted only that rule. [Selection and controls](protocol.md) · [Original full-rule arms](../original-budget-pairs/) · [Short paired trials](../persistent-timeouts/) · [Summary and hashes](summary.json)","",
           "| Original figure | Omitted rule | 600-second omission | Stage | Goal reached | Reproduced transcript gain |",
           "|---|---|---|---|---|---|"]
    for name,row in rows.items():
        arm=row["arms"].get("omitted",{})
        label=name.removeprefix("latvia/")
        if arm:
            label=f"[{label}](records/{name}/)"
        lines.append(f"| {label} | {row['rule'] or '—'} | {arm.get('outcome','—')} | {arm.get('stage','—')} | {'yes' if arm.get('goal_reached') else '—' if not arm else 'no'} | {'yes' if row['reproduced'] else 'no'} |")
    (OUTPUT/"README.md").write_text("\n".join(lines)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--checkout",type=Path)
    p.add_argument("--lane",type=int,choices=range(len(CPUS)))
    args=p.parse_args()
    if args.checkout and args.lane is None:
        p.error("--checkout requires --lane")
    run(args.lane,args.checkout.resolve() if args.checkout else None)
