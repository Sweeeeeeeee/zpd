"""Plan, train or test one portable Geo-LM configuration.

Run from a checkout with the tracked GenesisGeo archive. Planning and data
preparation use only the Python standard library. The numerical runtime is
imported only when the operator chooses to train or test.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager, ExitStack
from datetime import datetime, timezone
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
GEO_LM = ROOT / "geo-lm"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(GEO_LM))

from datagen.audit_genesisgeo_split import example_keys
from geo_lm.config import ModelConfig

PRESETS = GEO_LM / "configs/hardware.json"
SOURCE = ROOT / "data/genesisgeo/train.txt.gz"
SPLITS = ("train", "val", "test")
SPLIT_VERSION = "genesisgeo-figure-v1"
DEFAULT_OUTPUT = GEO_LM / "runs/apmaciba"
RUNTIME_ENV = ROOT / ".venv-zpd"
GIB = 1024**3


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as tmp:
        json.dump(value, tmp, indent=2, ensure_ascii=False)
        tmp.write("\n")
    os.replace(tmp.name, path)


@contextmanager
def locked(path, wait=False):
    """Release the advisory lock when the process exits, including after a crash."""
    with path.open("a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt
                if lock.tell() == 0:
                    lock.write(b"0")
                    lock.flush()
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK if wait else msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX if wait else fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError(f"Šo mapi pašlaik lieto cita palaišana: {path.parent}") from exc
        yield


def figure_split(line):
    figure = example_keys(line)[1]
    encoded = json.dumps(figure, separators=(",", ":"), ensure_ascii=True).encode()
    bucket = int.from_bytes(hashlib.sha256(encoded).digest()[:8], "big") % 100
    if bucket < 2:
        return "test"
    if bucket < 4:
        return "val"
    return "train"


def prepare_split(source, root, source_sha, expected_hashes):
    """Publish all three files atomically, rechecking prior artifacts on resume."""
    target = root / SPLIT_VERSION
    root.mkdir(parents=True, exist_ok=True)
    with locked(root / (SPLIT_VERSION + ".lock"), wait=True):
        if not target.exists():
            with tempfile.TemporaryDirectory(dir=root) as work:
                tmp = Path(work) / SPLIT_VERSION
                tmp.mkdir()
                counts = dict.fromkeys(SPLITS, 0)
                with gzip.open(source, "rt", encoding="utf-8") as lines, ExitStack() as stack:
                    files = {key: stack.enter_context((tmp / (key + ".txt")).open("wb")) for key in SPLITS}
                    for line in lines:
                        key = figure_split(line)
                        files[key].write((line.rstrip("\r\n") + "\n").encode())
                        counts[key] += 1
                if not all(counts.values()):
                    raise ValueError(f"Katrā no trim kopām jābūt piemēriem: {counts}")
                manifest = {"version": SPLIT_VERSION, "source_sha256": source_sha, "rows": counts,
                            "sha256": {key: digest(tmp / (key + ".txt")) for key in SPLITS}}
                if manifest["sha256"] != expected_hashes:
                    raise ValueError("Sagatavotās kopas atšķiras no paredzētajām kontrolsummām.")
                write_json(tmp / "split.json", manifest)
                tmp.rename(target)
        manifest = read_json(target / "split.json")
        hashes = {key: digest(target / (key + ".txt")) for key in SPLITS}
        if (manifest["version"] != SPLIT_VERSION or manifest["source_sha256"] != source_sha
                or manifest["sha256"] != hashes or hashes != expected_hashes):
            raise ValueError(f"Datu datnes atšķiras no saglabātā dalījuma: {target}")
    return target, manifest


def managed_python(device, install):
    """Find or prepare the kit's private runtime without changing the caller's Python."""
    import venv

    scripts = RUNTIME_ENV / ("Scripts" if os.name == "nt" else "bin")
    python = scripts / ("python.exe" if os.name == "nt" else "python")

    def usable():
        return python.is_file() and subprocess.run(
            [str(python), "-I", "-c", "import numpy, torch"], stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, check=False,
        ).returncode == 0

    if not install:
        return python if usable() else None
    RUNTIME_ENV.mkdir(exist_ok=True)
    with locked(RUNTIME_ENV / "install.lock", wait=True):
        if usable():
            return python
        venv.EnvBuilder(with_pip=True).create(RUNTIME_ENV)
        pip = [str(python), "-m", "pip", "install"]
        if sys.platform == "darwin":
            # The macOS wheel includes the Apple Metal backend.
            subprocess.run([*pip, "torch", "numpy"], check=True)
        else:
            subprocess.run([*pip, "uv"], check=True)
            uv = scripts / ("uv.exe" if os.name == "nt" else "uv")
            backend = "cpu" if device == "cpu" else "auto"
            subprocess.run([str(uv), "pip", "install", "--python", str(python),
                            "--torch-backend", backend, "torch", "numpy"], check=True)
        if not usable():
            raise ValueError(f"PyTorch neizdevās ielādēt vidē {RUNTIME_ENV}.")
    return python


def hardware(requested):
    try:
        import torch
    except ImportError as exc:
        raise ValueError("Šim Python vajadzīgs aparatūrai atbilstošs PyTorch. "
                         "Instalācijas izvēlne: https://pytorch.org/get-started/locally/") from exc
    from geo_lm.model import pick_device

    device = pick_device(requested)
    facts = {"device": str(device), "torch": str(torch.__version__), "python": platform.python_version()}
    facts["started_at"] = datetime.now(timezone.utc).isoformat()
    if device.type == "cuda":
        if not torch.cuda.is_available():
            raise ValueError("PyTorch nevar izmantot CUDA. Pārbaudi GPU draiveri un PyTorch būvējumu.")
        free, total = torch.cuda.mem_get_info()
        facts.update(accelerator=torch.cuda.get_device_name(), free_gib=free/GIB, total_gib=total/GIB)
    elif device.type == "mps" and not (hasattr(torch.backends, "mps") and torch.backends.mps.is_available()):
        raise ValueError("Šajā vidē nav pieejama MPS ierīce.")
    return device, facts


def microbatch_for(model, hardware_info, override, effective):
    if override is not None:
        micro = override
    elif hardware_info["device"] == "cuda":
        # Conservative starting buckets. Activations and kernels also consume memory.
        free = hardware_info["free_gib"]
        micro = 2
        for threshold in (8, 16, 24, 40):
            if free >= threshold:
                micro *= 2
        if model.n_embd >= 768:
            micro //= 2
    else:
        micro = 2
    if not 1 <= micro <= effective or effective % micro:
        raise ValueError(f"Mikropartijai jābūt pozitīvam skaitļa {effective} dalītājam.")
    return micro


def recommended_profile(facts):
    free = facts.get("free_gib", 0)
    if facts["device"] == "cuda" and free >= 16:
        return "large"
    if facts["device"] == "cuda" and free >= 6:
        return "medium"
    return "small"


def show_hardware(facts):
    device = facts.get("accelerator", facts["device"])
    memory = f", brīvi {facts['free_gib']:.1f} no {facts['total_gib']:.1f} GiB" if "free_gib" in facts else ""
    print(f"PyTorch {facts['torch']}, apmācības ierīce: {device}{memory}.")
    if facts["device"] == "cpu":
        print("Apmācībai izvēlēts procesors. " + (platform.processor() or platform.machine()))
    print(f"Ieteicamais sākuma profils: {recommended_profile(facts)}.")


def source_versions():
    relative = ["geo-lm/geo_lm/" + name for name in
                ("config.py", "model.py", "checkpoint.py", "train.py", "tokenizer.py")]
    relative.append("datagen/audit_genesisgeo_split.py")
    relative.append("geo-lm/scripts/palaist.py")
    return {name: digest(ROOT / name) for name in relative}


def pack(destination):
    """Include just training, text evaluation, the checked source data and the operator guide."""
    if destination.suffix.lower() != ".zip":
        raise ValueError("--pack vajadzīgs ZIP datnes nosaukums.")
    files = set(source_versions()) | {
        "geo-lm/geo_lm/__init__.py", "geo-lm/scripts/eval_aux.py", "geo-lm/configs/hardware.json",
        "geo-lm/scripts/overnight.py", "geo-lm/scripts/overnight_results.py",
        "data/genesisgeo/meta.json", "data/genesisgeo/train.txt.gz", "datagen/__init__.py",
        "datagen/GenesisGeo-LICENSE.txt", "START-WINDOWS.cmd",
        "pipeline/__init__.py", "pipeline/tools.py", "pipeline/translate.py", "docs/apmacibas-palaisana.md",
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as work:
        staged = Path(work) / "bundle.zip"
        with zipfile.ZipFile(staged, "w") as archive:
            for name in sorted(files):
                item = zipfile.ZipInfo(name)  # fixed timestamp for repeatable packaging
                item.external_attr = 0o644 << 16
                compression = zipfile.ZIP_STORED if name.endswith(".gz") else zipfile.ZIP_DEFLATED
                contents = (ROOT / name).read_bytes()
                if name.endswith(".cmd"):
                    contents = contents.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
                archive.writestr(item, contents, compress_type=compression)
        staged.replace(destination)
    print(f"{destination}: {destination.stat().st_size/2**20:.1f} MiB; SHA-256 {digest(destination)}")


def plan_summary(profile, model, config, micro, output):
    params = model.parameter_count()
    train = config["train"]
    print(f"{profile}: {params:,} parametri; {model.n_layer} slāņi, {model.n_head} galvas, "
          f"platums {model.n_embd}; {model.feed_forward.upper()}.")
    print(f"AdamW β=({train['beta1']}, {train['beta2']}), svaru dilšana {train['weight_decay']}, "
          f"gradienta normas robeža {train['grad_clip']}.")
    print(f"{train['max_steps']} optimizatora soļi; {train['warmup_steps']} iesildīšanas soļi līdz "
          f"{train['lr']}, pēc tam kosinusa grafiks līdz aptuveni {train['min_lr']}.")
    effective = config["effective_batch"]
    detail = f"{micro} × {effective // micro}" if micro else "mikropartiju pielāgo ierīcei"
    print(f"Līdz {effective} piemēriem vienā svaru atjaunināšanā ({detail}).")
    print(f"FP32 svariem, gradientiem un abiem AdamW momentiem vien vajag {16 * params/GIB:.2f} GiB. "
          "Aktivāciju un PyTorch darba atmiņa jāpieskaita.")
    print(f"Izvade: {output}")


def is_complete(out, max_steps):
    log = out / "log.jsonl"
    if not log.is_file():
        return False
    with log.open(encoding="utf-8") as stream:
        for line in stream:
            if line.endswith("\n"):
                event = json.loads(line)
                if event["event"] == "finish" and event["step"] == max_steps:
                    return True
    return False


def run_experiment(args, config, model, source_sha, facts, micro, *, deadline=None):
    from geo_lm.train import TrainConfig, train, training_precision
    import torch

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with locked(out / "run.lock"):
        spec_path = out / "run.json"
        previous = read_json(spec_path) if spec_path.exists() else None
        if previous is None and any(p.name != "run.lock" for p in out.iterdir()):
            raise ValueError(f"Jaunai apmācībai vajag tukšu izvades mapi. Izvēlies --out: {out}")
        if previous and args.microbatch is None:
            micro = previous["train"]["batch_size"]
        data, split = prepare_split(SOURCE, args.data_dir, source_sha, config["split_sha256"])
        precision = training_precision(torch.device(facts["device"]), config["train"]["precision"])
        options = dict(config["train"], batch_size=micro, grad_accum=config["effective_batch"] // micro,
                       precision=precision, seed=args.seed, device=facts["device"], num_threads=args.threads)
        spec = {"profile": args.profile, "model": model.to_dict(), "train": options,
                "split": split, "sources": source_versions()}
        if previous is not None and spec != previous:
            raise ValueError("Saglabātais modelis, dati, pirmkods vai apmācības iestatījumi atšķiras. "
                             "Atjauno iepriekšējos iestatījumus vai norādi jaunu --out mapi.")
        if previous is not None and is_complete(out, options["max_steps"]):
            if not (out / "best.pt").is_file() or not (out / "last.pt").is_file():
                raise ValueError(f"Žurnālā apmācība pabeigta, bet trūkst kontrolpunkta: {out}")
            print(f"Apmācība jau pabeigta: {out}. Testkopas pārbaudei izvēlies --test.")
            return
        if previous is not None and not (out / "last.pt").is_file() and (out / "log.jsonl").exists():
            raise ValueError("Palaišana pārtrūka pirms pirmā pilnā last.pt. Sāc no jauna citā --out mapē.")
        if previous is None:
            write_json(spec_path, spec)
        write_json(out / "model.json", model.to_dict())
        with (out / "hardware.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(facts, ensure_ascii=False) + "\n")
        cfg = TrainConfig(model_config=str(out / "model.json"), train_data=str(data / "train.txt"),
                          val_data=str(data / "val.txt"), out_dir=str(out), **options)
        print(f"Dalījums: {split['rows']}. Apmācības precizitāte: {precision}.", flush=True)
        return train(cfg, deadline=deadline) if deadline is not None else train(cfg)


def test_checkpoint(args, config, source_sha, facts):
    out = args.out.resolve()
    spec = read_json(out / "run.json")
    data, split = prepare_split(SOURCE, args.data_dir, source_sha, config["split_sha256"])
    if split != spec["split"]:
        raise ValueError("Izvēlētā testkopa atšķiras no apmācības sākumā fiksētās.")
    checkpoint = out / "best.pt"
    log = out / "log.jsonl"
    if not checkpoint.is_file() or not log.is_file():
        raise ValueError("Testēšanai vajag pabeigtu apmācību ar best.pt un log.jsonl.")
    with locked(out / "run.lock"):
        if not is_complete(out, spec["train"]["max_steps"]):
            raise ValueError("Žurnālā vēl nav pabeigtas apmācības ar visiem plānotajiem soļiem.")
        summary = out / "test.json"
        if summary.exists():
            raise ValueError(f"Šajā mapē jau ir testkopas novērtējums: {summary}")
        cmd = [sys.executable, str(GEO_LM / "scripts/eval_aux.py"), str(checkpoint),
               "--val", str(data / "test.txt"), "--n", "0", "--beam", "4", "--device", facts["device"],
               "--threads", str(args.threads), "--rows", str(out / "test-predictions.jsonl.gz"),
               "--out", str(summary)]
        subprocess.run(cmd, check=True)


def scanner_configs(out, device):
    """Keep the original one-level search settings; replace just the proposal model."""
    template = ROOT / "pipeline/configs/domains_transformer/circles_transformer.json"
    if not template.is_file():
        raise ValueError("Skenera pārbaudei palaiž šo komandu pilnajā projekta repozitorijā.")
    checkpoint = (out / "best.pt").resolve()
    fingerprint = digest(checkpoint)
    combined = read_json(template)
    combined["tools"]["transformer"]["options"]["checkpoint"] = str(checkpoint)
    combined["tools"]["transformer"]["options"]["device"] = "cpu" if device == "auto" else device
    combined["strict_tools"] = True
    combined["_comment"] = "Geo-LM un heiristikas vienā palīgkonstrukcijas meklēšanas līmenī."
    control = read_json(template)
    control["tools"]["transformer"] = {"enabled": False}
    control["proposer_order"] = ["heuristics"]
    control["strict_tools"] = True
    control["_comment"] = "Tie paši meklēšanas nosacījumi ar ieprogrammētiem ieteikumiem."
    folder = out / "scanner"
    folder.mkdir(exist_ok=True)
    write_json(folder / "kontrole.json", control)
    write_json(folder / ("modelis-" + fingerprint[:12] + ".json"), combined)
    print(f"{folder}; best.pt SHA-256 {fingerprint}")


def main(argv=None):
    config = read_json(PRESETS)
    parser = argparse.ArgumentParser(description="Geo-LM apmācība un atliktās testkopas pārbaude.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--plan", action="store_true", help="parādīt plānu bez failu rakstīšanas un PyTorch")
    modes.add_argument("--setup", action="store_true", help="sagatavot PyTorch vidi, nesākot apmācību vai testu")
    modes.add_argument("--prepare", action="store_true", help="sagatavot tikai normalizēto figūru dalījumu")
    modes.add_argument("--pack", type=Path, metavar="DATNE.zip", help="sagatavot pārnesamu avota un datu komplektu")
    modes.add_argument("--run", action="store_true", help="sākt vai turpināt apmācību")
    modes.add_argument("--test", action="store_true", help="novērtēt pabeigtas apmācības best.pt atliktajā kopā")
    modes.add_argument("--scanner-configs", action="store_true",
                       help="pilnajā repozitorijā sagatavot skenera salīdzinājumu ar un bez modeļa")
    parser.add_argument("--profile", choices=config["models"], default=None)
    parser.add_argument("--device", choices=("auto", "cuda", "mps", "cpu"), default="auto")
    parser.add_argument("--microbatch", type=int, help="piemēri vienā mikropartijā")
    parser.add_argument("--threads", type=int, default=2, help="PyTorch CPU pavedienu skaits")
    parser.add_argument("--seed", type=int, default=config["train"]["seed"])
    parser.add_argument("--out", type=Path, help="izvade, pēc noklusējuma geo-lm/runs/apmaciba/PROFILS-SEKLA")
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data/genesisgeo",
                        help="pastāvīga mape normalizēto datu dalījumam")
    args = parser.parse_args(argv)
    actions = (args.plan, args.setup, args.prepare, args.run, args.test, args.pack, args.scanner_configs)
    interactive = sys.stdin.isatty() and not any(actions)
    try:
        if interactive or args.setup or args.run or args.test:
            use_private = (os.name == "nt" and os.environ.get("ZPD_PRIVATE_RUNTIME") == "1"
                           and Path(sys.prefix).resolve() != RUNTIME_ENV.resolve())
            if use_private or importlib.util.find_spec("torch") is None:
                python = managed_python(args.device, install=False)
                if python is None:
                    install = args.setup
                    if interactive:
                        install = input("Šim Python nav PyTorch. Lejupielādēt to komplekta privātajā vidē? [J/n] ").strip().lower() in ("", "j", "jā", "y")
                        if not install:
                            return
                    if not install:
                        raise ValueError("Sagatavo vidi ar python geo-lm/scripts/palaist.py --setup.")
                    python = managed_python(args.device, install=True)
                args_to_pass = sys.argv[1:] if argv is None else argv
                command = [str(python), str(Path(__file__).resolve()), *args_to_pass]
                raise SystemExit(subprocess.run(command).returncode)
            if args.setup:
                _, facts = hardware(args.device)
                show_hardware(facts)
                print(f"Vide gatava: {sys.executable}")
                return
        if interactive and not args.profile:
            _, detected = hardware(args.device)
            show_hardware(detected)
            names = list(config["models"])
            suggested = str(names.index(recommended_profile(detected)) + 1)
            for i, (name, entry) in enumerate(config["models"].items(), 1):
                model = ModelConfig.from_dict(config["model_defaults"] | entry)
                print(f"{i}. {name} ({model.parameter_count()/1e6:.1f} milj.; {model.feed_forward.upper()})")
            selection = input(f"Izvēlies modeli [{suggested}]: ").strip() or suggested
            if not selection.isdigit() or not 1 <= int(selection) <= len(names):
                raise ValueError("Nederīgs modeļa numurs.")
            args.profile = names[int(selection) - 1]
        args.profile = args.profile or "medium"
        args.out = args.out or DEFAULT_OUTPUT / f"{args.profile}-{args.seed}"
        if args.threads < 1:
            raise ValueError("CPU pavedienu skaitam jābūt vismaz vienam.")
        if args.microbatch is not None:
            if args.microbatch < 1 or config["effective_batch"] % args.microbatch:
                raise ValueError(f"Mikropartijai jābūt skaitļa {config['effective_batch']} pozitīvam dalītājam.")
        source_sha = digest(SOURCE)
        if source_sha != config["source_sha256"]:
            raise ValueError(f"Izplatītā GenesisGeo arhīva kontrolsumma atšķiras: {SOURCE}")
        if args.pack:
            return pack(args.pack)
        if args.scanner_configs:
            return scanner_configs(args.out, args.device)
        if args.prepare:
            path, spec = prepare_split(SOURCE, args.data_dir, source_sha, config["split_sha256"])
            print(f"{path}: {spec['rows']}")
            return
        model = ModelConfig.from_dict(config["model_defaults"] | config["models"][args.profile])
        if not interactive and not args.run and not args.test:
            plan_summary(args.profile, model, config, args.microbatch, args.out)
            print("Datu arhīva kontrolsumma pārbaudīta. Plāns neizpilda apmācību un vērtēšanu.")
            return
        _, facts = hardware(args.device)
        if args.test:
            test_checkpoint(args, config, source_sha, facts)
            return
        if args.device == "auto" and facts["device"] == "cpu" and not interactive:
            raise ValueError("GPU nav atrasts. Lai apzināti izmantotu CPU, pievieno --device cpu.")
        if (args.out / "run.json").is_file() and args.microbatch is None:
            args.microbatch = read_json(args.out / "run.json")["train"]["batch_size"]
        micro = microbatch_for(model, facts, args.microbatch, config["effective_batch"])
        plan_summary(args.profile, model, config, micro, args.out)
        print(f"Ierīce: {facts.get('accelerator', facts['device'])}, PyTorch {facts['torch']}.")
        if interactive and input("Sākt vai turpināt apmācību? [j/N] ").strip().lower() not in ("j", "jā", "y"):
            return
        # Old and staged best (4 bytes/parameter each) and two full checkpoints (12 each).
        required_disk = 32 * model.parameter_count() + 128 * 1024**2
        existing = sum(f.stat().st_size for f in (args.out / "best.pt", args.out / "last.pt") if f.is_file())
        ancestor = next(p for p in (args.out, *args.out.parents) if p.exists())
        if shutil.disk_usage(ancestor).free + existing < required_disk:
            raise ValueError(f"Kontrolpunktiem paredzi vismaz {required_disk/GIB:.1f} GiB brīvas diska vietas.")
        if facts["device"] == "cuda" and facts["free_gib"] <= 16 * model.parameter_count()/GIB:
            raise ValueError("Brīvā GPU atmiņa ir par mazu jau svariem, gradientiem un AdamW momentiem.")
        run_experiment(args, config, model, source_sha, facts, micro)
    except (OSError, EOFError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
