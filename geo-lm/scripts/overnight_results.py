"""Package training records for sharing while keeping model weights on the training PC."""
from __future__ import annotations

import csv
import io
import json
import os
from pathlib import Path
import tempfile
import zipfile


def run_record(folder, root):
    spec = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    step = 0
    best_loss = None
    best_step = None
    finished = False
    log = folder / "log.jsonl"
    if log.is_file():
        with log.open(encoding="utf-8") as lines:
            for line in lines:
                if not line.endswith("\n"):
                    break  # A power loss can interrupt the final log write.
                event = json.loads(line)
                step = event.get("step", step)
                if event["event"] == "eval" and (best_loss is None or event["val_loss"] < best_loss):
                    best_loss = event["val_loss"]
                    best_step = step
                if event["event"] == "finish" and step == spec["train"]["max_steps"]:
                    finished = True
    weights = folder / "best.pt"
    return {
        "run": folder.relative_to(root).as_posix(), "profile": spec["profile"],
        "seed": spec["train"]["seed"], "planned_steps": spec["train"]["max_steps"],
        "last_logged_step": step, "finished": finished, "best_validation_loss": best_loss,
        "best_step": best_step, "weights": weights.relative_to(root).as_posix() if weights.is_file() else "",
    }


def write_handoff(root):
    """Atomically refresh the small report after each model or an orderly stop."""
    root = Path(root)
    rows = []
    selected = {}
    with tempfile.TemporaryDirectory(dir=root) as work:
        staged = Path(work) / "SEND-RESULTS.zip"
        with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for manifest in sorted(root.rglob("run.json")):
                folder = manifest.parent
                row = run_record(folder, root)
                rows.append(row)
                for name in ("run.json", "hardware.jsonl", "log.jsonl", "test.json"):
                    path = folder / name
                    if path.is_file():
                        archive.write(path, path.relative_to(root).as_posix())
                if row["finished"] and row["weights"] and row["best_validation_loss"] is not None:
                    prior = selected.get(row["profile"])
                    if prior is None or row["best_validation_loss"] < prior["best_validation_loss"]:
                        selected[row["profile"]] = row
            for name in ("queue.json", "budget.json", "overnight.log"):
                path = root / name
                if path.is_file():
                    archive.write(path, name)
            if rows:
                table = io.StringIO(newline="")
                writer = csv.DictWriter(table, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
                archive.writestr("runs.csv", table.getvalue())
            notes = [
                "Send this ZIP to share the settings, training progress and validation results.",
                "To share a trained model as well, attach the following best.pt file separately.",
                "Paths are relative to the folder containing SEND-RESULTS.zip.",
                "Per profile, the selection uses the lowest validation loss among finished runs.",
                "runs.csv lists partial and completed runs. Validation loss is not a test success rate.",
                "",
            ]
            for profile, row in sorted(selected.items()):
                notes.append(f"{profile}: {row['weights']}  (step {row['best_step']}, "
                             f"validation loss {row['best_validation_loss']:.5f})")
            if not selected:
                notes.append("No completed run with validated weights yet.")
            archive.writestr("WEIGHTS.txt", "\n".join(notes) + "\n")
        os.replace(staged, root / staged.name)
