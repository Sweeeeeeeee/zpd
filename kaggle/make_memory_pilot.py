"""Build a deadline-bounded, matched host-memory intervention for the private T4 pilot."""
import ast
import json
import sys
from datetime import datetime
from pathlib import Path

from make_cloud_benchmark import unattended_notebook, source

PLAN = Path(__file__).with_name("cloud_memory_pilot_plan.json")


def build():
    plan = json.loads(PLAN.read_text())
    previous = json.loads(PLAN.with_name("cloud_external_pilot_plan.json").read_text())
    adjustable = {"proposer_memory_mib", "session_seconds", "save_margin_seconds", "latest_start_utc", "absolute_stop_utc"}
    if {k: v for k, v in plan.items() if k not in adjustable} != {k: v for k, v in previous.items() if k not in adjustable}:
        raise ValueError("Matched inputs differ from the earlier pilot")
    latest, stop = (datetime.fromisoformat(plan[k]) for k in ("latest_start_utc", "absolute_stop_utc"))
    if latest.tzinfo is None or stop.tzinfo is None or (stop - latest).total_seconds() < plan["session_seconds"]:
        raise ValueError("The host session limit must fit inside the study window")
    book = unattended_notebook(PLAN)
    cells = {c["id"]: c for c in book["cells"]}
    source(cells["overview"], "# Matched T4 memory intervention\n\nRepeat the previous four-case pilot at 8 GiB of host process-tree memory per proposer. Deduction retains its original limit.")
    current = "".join(cells["options"]["source"])
    guard = ("from datetime import datetime, timezone\n"
             f"if datetime.now(timezone.utc) >= datetime.fromisoformat({plan['latest_start_utc']!r}):\n"
             "    raise SystemExit('Study window closed before allocation')\n")
    source(cells["options"], guard + current)
    src = "".join(cells["fetch-and-verify"]["source"])
    source(cells["fetch-and-verify"], src + '''
for domain in DOMAINS:
    for policy in MODELS:
        path = SOURCE / "pipeline" / "configs" / "compare" / domain / (policy + ".json")
        config = json.loads(path.read_text())
        if config["budget"]["memory_mb"] >= PLAN["proposer_memory_mib"]:
            raise ValueError("Expected a strictly increased host limit")
        config["budget"]["memory_mb"] = PLAN["proposer_memory_mib"]
        path.write_text(json.dumps(config, indent=2) + "\\n")
''')
    for cell in book["cells"]:
        if cell["cell_type"] == "code":
            ast.parse("".join(cell["source"]))
    return book


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(build(), ensure_ascii=False, indent=2) + "\n")
