"""Bind a scanner dataset to the reviewed source placements and frozen group plan."""
import hashlib
import json

from bench.scanner_holdout import MANIFEST, digest, draft_targets, target_digest
from bench.scanner_placements import REGISTER, placement_reviews


def reviewed_placements(dataset, plan_path, inputs):
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if dataset.name not in ("latvian-inputs.txt", "usamo-inputs.txt"):
        raise ValueError("A reviewed run needs latvian-inputs.txt or usamo-inputs.txt.")
    cohort = dataset.name.split("-", 1)[0]
    if (plan.get("kind") != "reviewed scanner inputs"
            or plan.get("cohort_sha256") != hashlib.sha256(MANIFEST.read_bytes()).hexdigest()):
        raise ValueError("The reviewed plan refers to a different cohort.")
    registered = json.loads(REGISTER.read_text(encoding="utf-8"))
    review_hash = digest(json.dumps(registered, ensure_ascii=False, separators=(",", ":")))
    if plan.get("review_sha256") != review_hash:
        raise ValueError("The input review changed after the plan was frozen.")
    files = plan["files_sha256"]
    if files.get(dataset.name) != hashlib.sha256(dataset.read_bytes()).hexdigest():
        raise ValueError("The reviewed dataset checksum changed.")
    group_path = plan_path.parent / f"{cohort}-groups.json"
    if files.get(group_path.name) != hashlib.sha256(group_path.read_bytes()).hexdigest():
        raise ValueError("The reviewed group map checksum changed.")
    group_map = json.loads(group_path.read_text(encoding="utf-8"))
    decisions = plan["decisions"][cohort]
    expected_ids = [r["id"] for r in json.loads(MANIFEST.read_text(encoding="utf-8"))[cohort]]
    if list(group_map) != expected_ids or set(decisions) != set(group_map):
        raise ValueError("The reviewed plan must preserve all original groups.")
    drafts = draft_targets(registered)[cohort]
    for ident, goals in group_map.items():
        decision = decisions[ident]
        if decision.get("decision") != ("include" if goals else "exclude"):
            raise ValueError(f"{ident}: the group map differs from its stored inclusion decision.")
        if not isinstance(decision.get("reason"), str) or not decision["reason"].strip():
            raise ValueError(f"{ident}: the stored decision needs a reason.")
        if goals and (goals != list(drafts[ident]) or decision.get("draft_sha256") != target_digest(drafts[ident])):
            raise ValueError(f"{ident}: the included goals differ from the registered group draft.")
    if [goal for group in group_map.values() for goal in group] != [row["id"] for row in inputs]:
        raise ValueError("The dataset order differs from the frozen group map.")
    current = placement_reviews(cohort)
    reviews = {}
    for row in inputs:
        name, problem = row["id"], row["input"]
        placement = current.get(name, {}).get("placement_review")
        if not isinstance(problem, str) or not placement or placement["draft_sha256"] != digest(problem):
            raise ValueError(f"{name}: the reviewed input or source placements differ from the current register.")
        reviews[name] = placement
    return reviews


def disc_noncollinearity(problem, review, triples):
    """Use a reviewed exterior condition to rule out antipodal radii."""
    from bench.scanner_certificate import equal_length_steps, given_lengths, side

    if review["draft_sha256"] != digest(problem):
        raise ValueError("The source conditions refer to a different construction.")
    setup = problem.partition(" ? ")[0]
    lengths, _ = given_lengths(setup)
    interior = {}
    exterior = []
    for expression, _ in review["checks"]:
        predicate, *names = expression.split()
        if predicate in ("inside_circumcircle", "outside_circumcircle"):
            point, *vertices = names
            disc = tuple(sorted(vertices))
            if predicate == "inside_circumcircle":
                interior.setdefault(disc, set()).add(point)
            else:
                exterior.append((point, disc))
    proofs = []
    for triple in triples:
        if len(triple) != 3 or len(set(triple)) != 3:
            continue
        for center, disc in exterior:
            if center not in triple:
                continue
            a, b = (name for name in triple if name != center)
            closed = set(disc) | interior.get(disc, set())
            if not {a, b} <= closed:
                continue
            radii = equal_length_steps(lengths, side(center, a), side(center, b))
            if radii:
                proofs.append({"points": list(triple), "method": "Equal radii and convexity of the source disk",
                               "equal_radii": radii, "exterior_point": center, "disk_through": list(disc),
                               "inside_or_on_disk": [a, b],
                               "reason": "Collinear endpoints with equal radii would put the center at their midpoint, inside the closed disk."})
                break
    return proofs
