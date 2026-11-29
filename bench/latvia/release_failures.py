"""Summarize the final diagnostic cohorts against the original 43-figure investigation."""
import json

from bench.latvia.scan_plan import sha256


def read(path):
    return json.loads(path.read_text())


def collect(domain):
    dirs = ("long-budget-extraction", "persistent-timeouts", "persistent-long-omissions")
    if not all((domain / folder / "summary.json").is_file() for folder in dirs):
        return None
    graphs, short, longer = (read(domain / folder / "summary.json")["cases"] for folder in dirs)
    pairs = read(domain / "original-budget-pairs/summary.json")["cases"]
    original = read(domain / "original-input-stages/summary.json")["cases"]
    if len(original) != 43 or not set(pairs) <= original.keys():
        raise ValueError("The original study population changed")
    def selected(stage):
        return {n for n, r in pairs.items() if r["arms"]["1-600"]["stage"] == stage
                and r["arms"]["1-600"]["outcome"] == "wall_time_limit"}
    if set(graphs) != selected("extract_proof_dependencies") or set(short) != set(longer) or set(short) != selected("deduction"):
        raise ValueError("The longer-budget case selections disagree")
    residuals = {r["name"]:r for r in read(domain/"exact-coordinates/residuals.json")["cases"]}
    for name, row in graphs.items():
        if sha256(domain/dirs[0]/"records"/(name+".json")) != row["sha256"]:
            raise ValueError(f"Changed graph record for {name}")
        evidence = residuals[name]
        if (evidence["outcome"] != "identity" or not evidence["branches"] or
                any(not g["residuals"] or any(v != "0" for v in g["residuals"])
                    for branch in evidence["branches"] for g in branch["goals"])):
            raise ValueError(f"Missing independent coordinate certificate for {name}")
    for name, row in longer.items():
        if row["rule"] != short[name]["target"]:
            raise ValueError(f"Selected rule differs on {name}")
        for arm, evidence in row["arms"].items():
            if sha256(domain/dirs[2]/"records"/name/(arm+".json")) != evidence["sha256"]:
                raise ValueError(f"Changed omission measurement on {name}")
        for key, evidence in short[name]["comparison"].items():
            if sha256(domain/dirs[1]/"records"/name/(key+".json")) != evidence["sha256"]:
                raise ValueError(f"Changed paired control on {name}")
    return graphs, short, longer


def omission_graphs(domain, longer):
    base = domain/"omission-extraction"
    path = base/"summary.json"
    if not path.is_file():
        return None
    rows = read(path)["cases"]
    expected = {n for n, item in longer.items() if item["arms"] and item["arms"]["omitted"]["goal_reached"]
                and item["arms"]["omitted"]["stage"] == "extract_proof_dependencies"
                and item["arms"]["omitted"]["outcome"] == "wall_time_limit"}
    if expected != rows.keys():
        raise ValueError("The omission graph set differs from its full-pipeline controls")
    for name, row in rows.items():
        if sha256(base/"records"/(name+".json")) != row["sha256"]:
            raise ValueError(f"Changed omitted-rule graph for {name}")
    return rows


def reports(domain):
    data = collect(domain)
    if data is None:
        return "", ""
    graphs, short, longer = data
    n = len(graphs)
    cycles = sum(bool(v["cycles"]) for v in graphs.values())
    restored = sum(v["all_goals"] for v in graphs.values())
    cohort = len(longer)
    formalizations = {v["name"]: v["formalization_sha256"] for v in map(json.loads, (domain/"failure-audit/problem-outcomes.jsonl").read_text().splitlines())}
    distinct = len({formalizations[n] for n in longer})
    tested = sum(bool(v["arms"]) for v in longer.values())
    goals = sum(v["arms"].get("omitted",{}).get("goal_reached", False) for v in longer.values())
    distinct_goals = len({formalizations[name] for name, row in longer.items()
                          if row["arms"].get("omitted", {}).get("goal_reached", False)})
    printed = sum(v["arms"].get("omitted",{}).get("solved", False) for v in longer.values())
    reproduced = sum(v["reproduced"] for v in longer.values())
    selected_rules = {v["rule"] for v in longer.values() if v["rule"]}
    same_rule = selected_rules == {"r79"}
    selection_en = (f"In {tested} entries the most frequently sampled rule was r79, which divides equal segment lengths by the same nonzero length. "
                    if same_rule else f"In {tested} entries the profile identified a frequently sampled rule. ")
    selection_lv = (f"{tested} ierakstos visbiežāk novēroja likumu r79, kas vienādus nogriežņu garumus dala ar vienu un to pašu nenulles garumu. "
                    if same_rule else f"No tām {tested} figūrās pēc izpildes paraugiem izvēlējās vienu likumu. ")
    english = (
        f"On the {n} original figures that reached proof extraction at 600 seconds, a separate inspection found cyclic justifications on {cycles} and reconstructed every goal on {restored}. "
        f"The reconstructed steps retain their drawing conditions. Independent coordinate identities verified the encoded goals on all {n}. "
        f"At 600 seconds, {cohort} further contest entries ({distinct} distinct formalizations) still timed out inside deduction. " + selection_en +
        f"With that rule omitted, the solver reached the goal on {goals} entries ({distinct_goals} distinct formalizations) within 600 seconds and returned {printed} transcripts. "
        f"Repeating both arms confirmed a transcript gain on {reproduced} figures."
    )
    latvian = (
        f"No {n} figūrām, kurām 600~s limits beidzās izdrukas veidošanā, {cycles} pamatojumu grafos bija cikli. "
        f"Saglabājot zīmējuma nosacījumus, visu mērķu pamatojumu atjaunoja {restored} figūrām. "
        f"Vēl {cohort} ierakstos ar {distinct} atšķirīgām formalizācijām laiks beidzās dedukcijā. " + selection_lv + "Izlaižot izvēlēto likumu, "
        f"600~s pārbaudē mērķi sasniedza {goals} no {tested} ierakstiem ({distinct_goals} atšķirīgās formalizācijās), un izdruku ieguva {printed} gadījumos."
    )
    recovered = omission_graphs(domain, longer)
    if recovered:
        complete = sum(row["all_goals"] for row in recovered.values())
        cycle_cases = sum(bool(row["cycles"]) for row in recovered.values())
        english += (f" In a separate graph inspection of {len(recovered)} omitted-rule runs that reached extraction, "
                    f"{cycle_cases} graphs had cyclic dependencies and all goals could be reconstructed on {complete} figures.")
        latvian += (f" Atsevišķi pārbaudot šo mērķu pamatojumus, {complete} no {len(recovered)} figūrām "
                    "atjaunoja visu mērķu izvedumus.")
    named = domain/"orthocenter-control/summary.json"
    if named.is_file():
        result = read(named)
        if not result["original_coordinates_identical"]:
            raise ValueError("The original and augmented coordinates differ")
        arms = result["arms"]
        solved = sum(arms[f"{sec}-1-orthocenter"]["solved"] for sec in (60,600))
        for key, arm in arms.items():
            if sha256(named.parent/"records"/(key+".json")) != arm["sha256"]:
                raise ValueError(f"Orthocenter control changed at {key}")
        english += (f" On the figure without a selected rule, explicitly naming the orthocenter from the geometric proof "
                    f"returned a transcript at {solved} of the two tested budgets (60 and 600 seconds).")
    if (domain/"guided-incidence-repair/branch-witness.json").is_file():
        from bench.latvia.final_case_evidence import collect as case_evidence
        c=case_evidence(domain, controls_required=False)["counts"]
        english += (
            f" An existing Yuclid reference trace supplied intermediate targets and point assignments on {c['guided']} entries. "
            f"The original Python checker produced {c['before']} transcripts. With the incidence repair, it produced {c['after']}, "
            f"all identical on repeat. Of these, {c['root']} used the unchanged figure and {c['aux']} used a supplied auxiliary construction. "
            f"All {c['after']-c['before']} gains had encountered the same line-merge exception under guidance. "
            "On the remaining pentagon, a linear combination of four signed-area constraints proved the unchanged encoded goal. "
            f"Across the {c['guided']} contest entries, equations supported {c['with_context']} of {c['steps']} printed algebra steps "
            f"and independent coordinates justified {c['exact']} more. One of the other {c['unchecked']} fails on an exact convex example. "
            "The original quadrilateral goal still holds on both branches."
        )
        if "automatic" in c:
            english += (f" Automatic search with the same inputs and limits returned {c['automatic']['original']} transcripts "
                        f"with the original engine and {c['automatic']['revised']} with the repaired engine.")
        automatic_lv = ""
        if "automatic" in c:
            if any(c["automatic"].values()):
                automatic_lv = (f" Patstāvīgā meklēšanā tie paši ievaddati deva {c['automatic']['original']} izdrukas "
                                f"ar sākotnējo dzinēju un {c['automatic']['revised']} ar laboto dzinēju.")
            else:
                automatic_lv = " Patstāvīgā meklēšanā neviena no abām versijām izdruku neieguva."
            automatic_lv += " Meklēšanai atvēlēja 80~s, mērķa pārbaudei un izdrukai vēl 15~s."
        latvian = (
            f"Izdrukas veidošanā 600~s limits beidzās {n} sākotnējām figūrām. Visu mērķu pamatojumu atjaunoja {restored} figūrām. "
            f"Izlaižot bieži lietoto likumu r79, mērķi sasniedza {goals} no {tested} citiem ierakstiem, bet izdruku neieguva. "
            f"Vadoties pēc Yuclid risinājuma soļiem, sākotnējais Python dzinējs ieguva {c['before']} izdrukas no {c['guided']}, "
            f"bet pēc taišņu sapludināšanas labojuma ieguva visas {c['after']}." + automatic_lv + " "
            f"No {c['steps']} algebras soļiem {c['with_context']} pamatoja ar vienādojumiem un vēl {c['exact']} ar koordinātām. "
            f"Vienam no pārējiem {c['unchecked']} soļiem atrada izliektu četrstūri, kurā visi seši norādītie pieņēmumi izpildās, "
            "bet leņķu vienādība neizpildās. Uzdevuma galīgā malu vienādība saglabājas."
        )
    return english, latvian


def links(domain):
    data = collect(domain)
    if data is None:
        return {}
    graphs, short, longer = data
    details = {}
    stages = read(domain/"original-input-stages/summary.json")["cases"]
    histories = {row["name"]: row for row in map(json.loads, (domain/"failure-audit/problem-outcomes.jsonl").read_text().splitlines())}
    for n, stage in stages.items():
        if stage["replay"] not in {"line_merge_error", "deduction_exhausted"}:
            continue
        history = histories[n]
        native = read(domain/"yuclid-followup/records"/(n+".json"))
        if native["formalization_sha256"] != history["formalization_sha256"]:
            raise ValueError(f"Native cross-check used a different text for {n}")
        outcome = native["result"]
        if outcome["solved"] != bool(outcome["proof"]):
            raise ValueError(f"Invalid native transcript flag for {n}")
        if stage["replay"] == "line_merge_error":
            repair = history["merge_retry"].get("full-deduction")
            details[n] = (f" The [archived same-figure merge repair](../completed/retries.jsonl) ended in {repair}."
                          if repair else " The stage replay hit the line-merge exception.")
        else:
            details[n] = " The historical engine exhausted deduction on the unchanged figure."
        native_stop = "returned a transcript" if outcome["solved"] else "exhausted deduction"
        details[n] += (f" [Stock Yuclid on the same input](../yuclid-followup/records/{n}.json) {native_stop} "
                       "under its own rules and budget.")
    for n, v in graphs.items():
        details[n] = f" [600-second extraction follow-up](../long-budget-extraction/records/{n}.json) found {v['cycles']} cyclic components. All goals reconstructed, {'yes' if v['all_goals'] else 'no'}. [Independent exact check](../exact-coordinates/residuals.json)."
    rhombus = "latvia/regional/2001-02_52/grade12/p3"
    if rhombus in details:
        details[rhombus] += " [Vector proof of both equilateral-triangle goals](../long-budget-extraction/rhombus.md)."
    for n, v in longer.items():
        text = f" [Short rule profile and paired trials](../persistent-timeouts/records/{n}/)."
        if v["arms"]:
            r = v["arms"]["omitted"]
            text += f" [Omit {v['rule']} at 600 s](../persistent-long-omissions/records/{n}/) yielded {r['outcome']} / {r['stage']}. Reproduced transcript gain, {'yes' if v['reproduced'] else 'no'}."
        details[n] = text
    recovered = omission_graphs(domain, longer) or {}
    for name, row in recovered.items():
        details[name] += (f" [Goal-graph inspection after omission](../omission-extraction/records/{name}.json)"
                          f" found {row['cycles']} cyclic components. "
                          + ("Every goal was reconstructed." if row["all_goals"] else "The reconstruction was incomplete."))
    named = domain/"orthocenter-control/summary.json"
    if named.is_file():
        name = read(named)["name"]
        details[name] += " [Matched original and named-orthocenter figures at both budgets](../orthocenter-control/)."
    source=domain/"final-case-evidence/summary.json"
    if source.is_file():
        for name, row in read(source)["cases"].items():
            if row["route"]=="affine":
                evidence=" [Independent signed-area certificate](../affine-incidence/) proved the original encoded goal."
            else:
                input_kind="the supplied auxiliary construction" if row["augmented"] else "the unchanged figure"
                evidence=(f" Using {input_kind} and the reference steps, "
                          f"[the original checker](../{row['original_record']}) "
                          + ("printed a transcript." if row["original_guided"] else "encountered the line-merge exception.")
                          + f" [The repaired checker](../{row['revised_record']}) returned a repeatable transcript. "
                            f"[Matched automatic controls](../unguided-controls/records/{name}/).")
            details[name]=details.get(name,"")+evidence
    return details


def guided_groups(domain):
    source = domain / "final-case-evidence/summary.json"
    if not source.is_file():
        return []
    cases = [row for row in read(source)["cases"].values() if row["route"] == "guided"]
    groups = []
    for augmented in (False, True):
        group = [row for row in cases if row["augmented"] == augmented]
        counts = [len(group)]
        for role in ("original", "revised"):
            guided = "original_guided" if role == "original" else "repaired_guided"
            counts.extend([sum(row["automatic"][role]["runs"][0]["returned"] for row in group),
                           sum(row[guided] for row in group)])
        groups.append((augmented, counts))
    return groups


def guided_table(domain):
    """Render the matched search results grouped by the points supplied to the solver."""
    groups = guided_groups(domain)
    if not groups:
        return ""
    rows = []
    for augmented, counts in groups:
        label = "Supplied auxiliary construction" if augmented else "Original figure"
        rows.append(f'<tr><th scope="row">{label}</th>' + "".join(f"<td>{v}</td>" for v in counts) + "</tr>")
    headings = ("Figure supplied", "Contest entries", "Original, automatic", "Original, guided",
                "Repaired, automatic", "Repaired, guided")
    header = "".join(f'<th scope="col">{label}</th>' for label in headings)
    return ('<div class="scroll" tabindex="0" role="region" aria-label="Paired historical search results">'
            '<table><caption>Returned Python proof transcripts on entries with an existing Yuclid solution. '
            'Search used up to 80 seconds, followed by up to 15 seconds for goal checking and proof extraction.</caption>'
            f'<thead><tr>{header}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def guided_paper_rows(domain):
    groups = guided_groups(domain)
    rows = []
    for augmented, counts in groups:
        label = "Ar palīgkonstrukciju" if augmented else "Sākotnējā"
        rows.append(" & ".join([label, *map(str, counts)]) + r" \\")
    return "\n".join(rows)
