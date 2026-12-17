"""Verify both goals of the 2022 Latvian Open hexagon on the same convex drawing."""

import argparse
from hashlib import sha256
from pathlib import Path

from bench.latvia.scan import write_json
from bench.scanner_placements import check_drawing
from bench.scanner_solver import scan_problem
from pipeline.solve import Budget


SOURCE = ("https://www.nms.lu.lv/fileadmin/user_upload/lu_portal/projekti/nms.lu.lv/Arhivs/"
          "Olimpiades/AMO/2020-2030/_2022_AMO_uzdevumi.pdf#page=5")
SETUP = "a b c d = quadrangle a b c d; e = parallelogram e a b d; f = on_pline f e b c, on_pline f a c d"
GOALS = ("cong b c e f", "cong c d a f")


def run():
    results = []
    drawings = set()
    for goal in GOALS:
        problem = f"{SETUP} ? {goal}"
        source_review = {"draft_sha256": sha256(problem.encode()).hexdigest(),
                         "checks": [("convex a b c d e f", "Strictly convex hexagon in source order")]}
        for domain in ("full", "no_similarity"):
            result = scan_problem(problem, "deduction", domain,
                                  budget=Budget(time_s=12, load_s=15, cpu_s=24, memory_mb=1024),
                                  reuse_imports=True, source_review=source_review)
            failed = check_drawing({"placement_review": source_review}, result)
            if failed or not result["independently_verified"]:
                raise ValueError(f"{goal} with {domain}: {failed or result['reason']}")
            drawings.add(tuple(map(tuple, result["original_figure"])))
            results.append({"result": result, "placement_review": source_review, "failed_placement_checks": failed})
    if len(drawings) != 1:
        raise ValueError("Both goals and rule sets must use the same source-conforming drawing.")
    return {"id": "latvia/open/2021-22_47/grade09/p3", "source": SOURCE, "results": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write_json(args.output, run())
