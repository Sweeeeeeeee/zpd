# Olympiad geometry scanner: easy solutions in one geometry domain

This tool scans a folder of olympiad geometry problems and finds the ones with
an easy solution in a chosen geometry domain. A domain is a set of theorems,
with or without algebraic reasoning. The frozen Latvian scan searched within
the selected rules and allowed one auxiliary construction within its time and
memory limits. A construction can declare multiple points. Every successful
path in the frozen scan added at most one point. For each problem, the tool
stores the proof, auxiliary constructions, rules and resources. See the
[project description](apraksts.md).

The [results page](results/index.html) and [replication records](../results/local-cpu/README.md) cover the November 2026 local CPU evaluation. The [research paper](../zpd_darbs/preliminary/template_preliminary.pdf) presents the methods and findings in Latvian.

Under the hood it is a small, CPU-friendly reimplementation of the
AlphaGeometry idea. A deductive engine (Newclid's DDAR) proves everything it
can. When it gets stuck, other tools propose auxiliary points (a transformer
written from scratch, or simple human heuristics), and DDAR tries again. Every
part can be switched off or swapped from JSON configs, including individual
deduction rules.

| folder | what | task ([tasks.md](tasks.md)) |
|---|---|---|
| `ddar/` | Newclid setup, example runner, rule toggling (`rule_config.py`), solver construction (`engine.py`) | 1 |
| `geo-lm/` | the transformer, its tokenizer, training script and evaluation (`scripts/eval_aux.py`) | 2, 8 |
| `datagen/` | 100k training examples subsampled from GenesisGeo | 2 |
| `pipeline/` | tools, search, `solve()`, figure check, folder runner | 3 |
| `ddar/configs/domains/`, `pipeline/configs/domains/` | geometry domains (rule sets, with and without AR) in the easy setting ([domains.md](domains.md)); `pipeline/configs/domains_transformer/<domain>_transformer.json` adds the transformer (`mid`) | 6, 8 |
| `docs/` | all documentation (this file, one file per part, references) | all |
| `problems/examples/` | worked example problems | 4 |
| `problems/latvia/` | all Latvian olympiad problems from the NMS archive, the geometry subset, and its translations ([README](../problems/latvia/README.md)); built by `bench/latvia/` | 7 |
| `tests/` | tests for config loading, each tool, `solve()`, domains and the Latvian import | 5 |
| `bench/`, `results/` | problem store and sweeps, with every stored `solve()` result kept in git | 4, 9 |
| `zpd_darbs/` | the written ZPD paper: LaTeX template after the guidelines, preliminary version, figure scripts ([README](../zpd_darbs/README.md)) | 12 |

## Installation (CPU only, Linux, Python 3.11–3.13)

The Codespace runs `setup.sh` automatically. The script installs the Python
dependencies, unpacks the training split from `data/genesisgeo/*.txt.gz` and
runs the tests. On Debian or Ubuntu, omit `--no-tex` to install TeX Live for
the paper and slides. From the repository root:

```bash
PYTHON=python3.13 bash setup.sh --no-tex
source .venv-newclid/bin/activate
```

The default setup uses prebuilt wheels for Newclid and yuclid. The solver and
the published geometry scans run on CPU. If `.venv-newclid` was copied from
another machine and its Python path no longer resolves, install into a new
location and activate it.

```bash
PYTHON=python3.12 ZPD_VENV=/path/to/solver-venv bash setup.sh --no-tex
source /path/to/solver-venv/bin/activate
```

The launchers `bench/run_benchmarks.sh` and `bench/run_eval_proposers.sh` use
`.venv-newclid`. To build the paper with an alternative environment, pass its
interpreter as `make -C zpd_darbs PY=/path/to/solver-venv/bin/python`.

Run the tests and a quick check of the published archive from the repository
root with the new environment active.

```bash
python -m pytest -q
python -m bench show problems/examples/varignon
python -m pipeline.check_figure -f problems/examples/varignon.txt
```

## Reproduce the Latvian domain scan

The frozen scan used Python 3.12.1, Newclid 3.0.1, PyTorch 2.15.0+cpu,
NumPy 2.5.4, SymPy 1.14.0 and Pydantic 2.14.3. The following commands assume
a solver environment with those versions. They check the 65 formalizations
and 18 configurations against the archived [original inputs](../results/latvia-domains/completed/original-inputs.json)
and [revised inputs](../results/latvia-domains/completed/revised-inputs.json).

```bash
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
ZPD_PYTHON=$(command -v python)
ZPD_OUTPUT=$(mktemp -d /path/to/persistent-storage/latvia-scan.XXXXXXXX)
git worktree add --detach "$ZPD_OUTPUT/original-source" c5ae501
git worktree add --detach "$ZPD_OUTPUT/revised-source" e2cf28f

(
  cd "$ZPD_OUTPUT/original-source"
  PYTHONPATH=geo-lm "$ZPD_PYTHON" -m bench.latvia.scan "$ZPD_OUTPUT/original" --prepare-only
)
cmp "$ZPD_OUTPUT/original/inputs.json" results/latvia-domains/completed/original-inputs.json
(
  cd "$ZPD_OUTPUT/revised-source"
  PYTHONPATH=geo-lm "$ZPD_PYTHON" -m bench.latvia.scan "$ZPD_OUTPUT/revised" --prepare-only
)
cmp "$ZPD_OUTPUT/revised/inputs.json" results/latvia-domains/completed/revised-inputs.json
```

After both preflight comparisons pass, run the original scan without
`--prepare-only`, then run the affected cases with the revised solver. Each
runner resumes from its existing output directory. Package the results from
the reporting checkout.

```bash
(
  cd "$ZPD_OUTPUT/original-source"
  PYTHONPATH=geo-lm "$ZPD_PYTHON" -m bench.latvia.scan "$ZPD_OUTPUT/original"
)
(
  cd "$ZPD_OUTPUT/revised-source"
  PYTHONPATH=geo-lm "$ZPD_PYTHON" -m bench.latvia.retry_merges "$ZPD_OUTPUT/original" "$ZPD_OUTPUT/revised"
)
"$ZPD_PYTHON" -m bench.latvia.finalize "$ZPD_OUTPUT/original" "$ZPD_OUTPUT/revised" "$ZPD_OUTPUT/completed"
```

Wall times and outcomes near the search limit can vary with CPU and load.
To regenerate the existing HTML and paper inserts using the published
measurements, keep the checked-in scan files and run `python -m bench.publish`
from the repository root. [Domain settings and budgets](domains.md) ·
[Published scan and replay evidence](../results/latvia-domains/README.md)

### Rebuild the follow-up evidence from the saved measurements

From the project root in the same pinned research environment, the following commands reconcile existing case IDs and hashes and regenerate the case summaries, algebra certificates and final index. The historical scan files remain the input to these follow-ups.

```bash
for study in native_rule_replay native_rule_followup native_trace_frontier frontier_rule_check explicit_rule_witnesses mapper_transfer mapper_goal_exports frontier_continuation; do
    python "bench/latvia/$study.py"
done
for study in explain_rule_indices restore_historical_algebra trace_source_certificates replay_proof_audit circumcenter_replay_certificate mapper_bisector_certificate attribution_index; do
    python -m "bench.latvia.$study"
done
```

Fresh timed measurements use the checkout whose solver-source hashes match the original or repaired manifest. The 60-second rule replay and 180-second extension use logical CPUs 1 and 3, the native-frontier and supplied-assignment inspections use 5 and 9, and the factorial corrections and paired continuations use 7 and 11. The [two remaining matcher discrepancies](../results/latvia-domains/matched-mapper-omissions/) have separately forked ordinary and supplied-assignment checks, plus two full pipeline observations and an independent chord certificate. Each lane uses one library thread and niceness 10. Runs on different hardware or under different load can stop at a different intermediate graph. Existing records carry their individual inputs and can be resumed. [Matched replay](../results/latvia-domains/native-rule-replay/) · [Restoring cyclic justifications](../results/latvia-domains/historical-trace-restoration/) · [All 43 contest IDs](../results/latvia-domains/failure-audit/attribution.md)

The independent JGEX comparison uses its own four-core CPU protocol. After the saved local snapshot, `python -m bench.compare_external_sixty` checks the raw results and their frozen environment. For a released hosted study, `python -m bench.verify_hosted_comparison TAG --published-only` checks the public members, policy eligibility and matched outcomes without Kaggle credentials. [Local comparison](../results/compare-external/jgex-sixty/) · [Hosted plans and records](../results/compare-cloud/)

## Solve a problem

```bash
python -m pipeline.solve --config pipeline/configs/heuristics_only.json --time 60 --memory 2000 \
    -s "a b c = triangle a b c; h = orthocenter h a b c; d = reflect d h b c ? cyclic a b c d"
```

```python
from pipeline.solve import Budget, solve
r = solve(problem_text, "pipeline/configs/default.json", Budget(time_s=60, memory_mb=2000, cpu_s=0))
r.solved, r.proof, r.wall_time, r.peak_memory_mb, r.depth, r.rules_fired, r.tools_used, r.failure_reason
```

`solve()` runs the search in a child process. A watchdog kills the whole
process tree when the wall time, memory (RSS) or CPU time goes over the budget.
The failure reason then says which limit was hit.

For a folder of problems, one per `*.txt` file, see
[translation_guide.md](translation_guide.md):

```bash
python -m pipeline.check_figure -f problems/examples/varignon.txt     # numerical check of a translation
python -m pipeline.run_folder problems/examples --config pipeline/configs/default.json --check
```

## Problem collection and stored results (`bench/`)

Problems live in `problems/<set>/<name>.txt`. Each file has optional header
lines (`# description`, `# source: ...`, `# tags: ...`) followed by the
problem line. Each problem's `solve()` results are stored in
`results/<set>/<name>.json`, and that folder is committed to GitHub.

```bash
python -m bench run problems/examples --config pipeline/configs/ddar_only.json pipeline/configs/heuristics_only.json --time 60
python -m bench table problems/examples        # latest result per problem and config
python -m bench show problems/examples/varignon
python -m bench list problems/examples
```

Each problem file keeps one record per config and budget, with:
* **settings:** the enabled tools and their order, the DDAR engine, rule list
  and AR switch, the model and heuristic options, and the search limits;
* **resources:** available (time, memory, CPU budget) and used (wall time,
  peak memory, CPU time, DDAR calls);
* **outcome:** solved, failure reason, depth, auxiliary points, tools used,
  rules in the proof, rules fired, and the proof text.

Nothing about the particular run (date, commit, machine) is stored. A
combination that is already stored is skipped; `--force` replaces it. After
running, commit `results/`.

## Configs

**Pipeline** (`pipeline/configs/*.json`): which tools run, in what order, and the search limits.

```json
{
  "tools": {
    "ddar":        {"enabled": true,  "options": {"config": "ddar/configs/yuclid.json"}},
    "transformer": {"enabled": true,  "options": {"checkpoint": "geo-lm/runs/mini_long/best.pt", "beam_size": 4}},
    "heuristics":  {"enabled": true,  "options": {"kinds": ["midpoint", "circumcenter", "foot"], "max_candidates": 8}}
  },
  "proposer_order": ["transformer", "heuristics"],
  "search": {"max_depth": 2, "branching": 8, "max_frontier": 6, "max_ddar_calls": 80, "time_limit": 0}
}
```

Provided configs:
* `ddar_only.json`, `heuristics_only.json`
* `default.json`: heuristics + `mini_long`
* `mini_model.json`, `mini_long_model.json`, `mid_model.json`: one model without
  heuristics (`runs/mini`, 2.1M params, 1600 steps; `runs/mini_long`, 2.1M, 9000
  steps; `runs/mid`, 5.1M, 9000 steps), all in git
* `small_6300_model.json` and `small_final_model.json`: the 6,300-step and
  selected 20,000-step checkpoints for the 11.2M-parameter model, both in git
* `compare/<domain>/<proposer>.json`: the proposer comparison ([models.md](models.md)),
  written by `bench/compare_configs.py`
* `quick_model.json`, `tiny_model.json`: need `runs/quick` (200 steps) or the
  smoke-test `runs/tiny`, which are not in git; retrain to use them

**DDAR** (`ddar/configs/*.json`): which rules are on, and whether AR is on.

```json
{"name": "no_orthocenter", "engine": "python", "enabled_rules": "default", "disabled_rules": ["r43"], "ar": true}
```

**Training** (`geo-lm/configs/train_*.json`): see "How to train" below.

## How to disable a rule

1. Copy a DDAR config and list the rule in `disabled_rules`, or give an explicit
   `enabled_rules` list. Rule ids and descriptions are in
   `.venv-newclid/lib/python3.13/site-packages/newclid/all_rules.py`.
2. Use `"engine": "python"`. Rules are compiled into the yuclid engine, so it
   only accepts the stock set.
3. Point the pipeline's `ddar` tool at the new config:
   `"options": {"config": "ddar/configs/my_rules.json"}`.
4. Loading the config warns if the remaining rules can no longer use hypotheses
   that constructions produce, or can no longer prove some predicate. To compare
   rule sets on one problem:

```bash
python -m ddar.compare_rules -p orthocenter_consequence_aux ddar/configs/*.json
```

## How to add a tool

```python
# my_tools.py
from pipeline.tools import AuxConstruction, Tool

class ReflectionTool(Tool):
    name = "reflections"
    def __init__(self, max_candidates: int = 4):
        super().__init__(max_candidates=max_candidates)
    def run(self, state):                      # state: pipeline.tools.ProofState
        if state.problem_setup is None:        # DDAR has not drawn this state yet
            return None
        return [AuxConstruction(("x = mirror x a b",), self.name)]
```

Then register it in a pipeline config and add its name to `proposer_order`:

```json
"reflections": {"enabled": true, "class": "my_tools:ReflectionTool", "options": {"max_candidates": 4}}
```

To replace a built-in tool, set `class` on its entry.

## How to train

```bash
python -m datagen.genesisgeo --size 100000                          # data: data/genesisgeo/{train,val}.txt
                                                                    # (already in git as .txt.gz; setup.sh unpacks it)
cd geo-lm
python -m geo_lm.train --config configs/train_tiny.json             # 1-minute end-to-end check
python -m geo_lm.train --config configs/train_small.json            # ~11M params
python -m geo_lm.train --config configs/train_small.json --max_steps 5000 --batch_size 64 --lr 5e-4
```

* Every setting can be overridden on the command line.
* Checkpoints are saved to `geo-lm/runs/<name>/` as `last.pt` and `best.pt`,
  and a stopped run resumes when you rerun the same command.
* Each evaluation prints validation loss and exact-match accuracy.
* On the 2-core CPU used here, the small model runs at about 2.6 s per step,
  so 20k steps take about 14 h. A modest GPU does it in well under an hour.
* `pipeline/configs/default.json` uses `geo-lm/runs/mini_long/best.pt` (2.1M,
  9000 steps). The frozen Latvian scan uses `runs/mid/best.pt` (5.1M,
  9000 steps). The separate `small` (11.2M) CPU run completed 20,000 steps on
  98,008 training examples and selected the last checkpoint by validation
  loss. [Training log and evaluation](../results/local-cpu/README.md)

## Known limitations

* Newclid 3.0.1's Python engine has bugs. Three are handled in `ddar/engine.py`
  (without modifying Newclid); others remain (see [ddar.md](ddar.md)). It is
  also much slower than yuclid.
* The model speaks GenesisGeo's predicate format.
  * Its outputs are converted to Newclid constructions for `coll`, `perp`,
    `para`, `cong` and `cyclic`.
  * Proposals that use `eqangle` or `aconst` are dropped.
* Downloaded models (GenesisGeo, SmolLM2, Qwen, AlphaGeometry) are not in git
  (`models/hf/`, `models/ag1/`); `models/registry.json` lists where each comes
  from. AlphaGeometry needs its own environment and does not fit this Codespace
  ([models.md](models.md)).
* A Codespace stops after its idle timeout (counted from your last input, not
  from running jobs), and the timeout is fixed when the Codespace is created.
  Long training belongs on Kaggle or in several resumed sessions.
* The figure for each solve is drawn with one fixed seed (the `seed` option of
  the `ddar` tool, default 0). Use `pipeline.check_figure` to test several
  drawings.
* `pipeline/configs/default.json` needs `geo-lm/runs/mini_long/best.pt`
  (committed). Without it the transformer tool is switched off with a warning.

## Documentation

All documents are in `docs/`:

| file | content |
|---|---|
| [README.md](README.md) | this overview |
| [ddar.md](ddar.md) | task 1: Newclid on CPU, how rules and AR load, rule toggling, engine fixes |
| [rules.md](rules.md) | every rule with premises and conclusions, and where rules are stored |
| [geo-lm.md](geo-lm.md) | task 2: the transformer, tokenizer and training |
| [models.md](models.md) | proposer models compared (ours, GenesisGeo, AlphaGeometry, small general LLMs), AG1 setup, folder restructure plan |
| [datagen.md](datagen.md) | task 2: the GenesisGeo training data |
| [pipeline.md](pipeline.md) | task 3: tools, search and `solve()` |
| [translation_guide.md](translation_guide.md) | task 4: writing problems in Newclid syntax |
| [domains.md](domains.md) | task 6: the geometry domains and the easy setting |
| [rezultati.md](rezultati.md) | current results in Latvian: domains, auxiliary point sources, transformer training and evaluation |
| [atsauces.md](atsauces.md) | references |
| [apraksts.md](apraksts.md), [tasks.md](tasks.md) | project description (Latvian) and task list |
| [../problems/latvia/README.md](../problems/latvia/README.md) | task 7: the Latvian olympiad problems |
| [../zpd_darbs/README.md](../zpd_darbs/README.md) | task 12: the written ZPD paper (LaTeX template, preliminary version, figures) |
