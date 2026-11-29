"""Prepare a private CPU pilot using published, hash-checked AlphaGeometry assets."""
import ast
import json
from pathlib import Path
import sys
from make_cloud_benchmark import source, unattended_notebook
from make_remote_notebook import cell, notebook

PLAN = Path(__file__).with_name("cloud_ag1_pilot_plan.json")


def build():
    plan=json.loads(PLAN.read_text())
    reference=unattended_notebook(PLAN.with_name("cloud_external_pilot_plan.json"))
    base=notebook()
    original={x["id"]:x for x in base["cells"]}
    cells={x["id"]:x for x in reference["cells"]}
    source(cells["overview"],"# AlphaGeometry CPU pilot\n\nFour fixed JGEX inputs in three DD–AR domains. Each domain runs its deduction control first. The private notebook downloads only published software and model assets.")
    options="".join(original["options"]["source"])
    options=options.replace('MODELS = ["heuristics", "mini", "mini_long", "mid"]','MODELS = ["ag1"]')
    guard=("from datetime import datetime, timezone\nimport time\nSESSION_STARTED = time.monotonic()\n"
           f"PLAN = {plan!r}\n"
           "if datetime.now(timezone.utc) >= datetime.fromisoformat(PLAN['latest_start_utc']):\n"
           "    raise SystemExit('Study window closed before allocation')\n")
    source(cells["options"],guard+options)
    deps="".join(original["dependencies"]["source"])
    source(cells["dependencies"],deps)
    source(cells["run-guide"],"## Measured comparison")
    run="".join(cells["run"]["source"]).replace(', "--hf-dtype", HF_DTYPE','').replace(
            "The benchmark requires the pinned models and a working CUDA device","The benchmark requires the pinned AG1 CPU dependencies and weights")
    source(cells["run"],run)
    assets=cell("code","ag1-setup",'''
        from urllib.request import urlretrieve
        import tempfile
        asset = PLAN["external_models"]["ag1"]
        def checkout(url, revision, folder):
            folder.mkdir(parents=True)
            subprocess.run(["git","init","-q",str(folder)],check=True)
            subprocess.run(["git","-C",str(folder),"fetch","--depth=1",url,revision],check=True)
            subprocess.run(["git","-C",str(folder),"checkout","-q","--detach","FETCH_HEAD"],check=True)
            actual=subprocess.check_output(["git","-C",str(folder),"rev-parse","HEAD"],text=True).strip()
            if actual!=revision:
                raise ValueError("Unmatched public source revision")

        ag = SOURCE/"third_party/alphageometry"
        checkout(asset["source"],asset["revision"],ag)
        checkout(asset["meliad_source"],asset["meliad_revision"],ag/"meliad_lib/meliad")
        toolsdir = Path(tempfile.mkdtemp(prefix="ag-runtime-"))
        subprocess.run([sys.executable,"-m","pip","install","--quiet","--target",str(toolsdir),"uv==0.8.15"],check=True)
        uv = toolsdir/"bin/uv"
        subprocess.run([str(uv),"python","install","3.10"],check=True)
        subprocess.run([str(uv),"venv","--python","3.10","--seed",str(SOURCE/".venv-ag1")],check=True)
        agpy=SOURCE/".venv-ag1/bin/python"
        wheels=toolsdir/"wheels"
        wheels.mkdir()
        wheel="jaxlib-0.4.6-cp310-cp310-manylinux2014_x86_64.whl"
        urlretrieve("https://storage.googleapis.com/jax-releases/nocuda/"+wheel,wheels/wheel)
        subprocess.run([str(agpy),"-m","pip","install","--quiet","--no-cache-dir","--require-hashes",
                        "--find-links",str(wheels),"-r",str(ag/"requirements.txt")],check=True)
        subprocess.run([str(agpy),"-m","pip","install","--quiet","setuptools==69.5.1"],check=True)
        folder=SOURCE/"models/ag1/ag_ckpt_vocab"
        folder.mkdir(parents=True,exist_ok=True)
        for filename,field in (("checkpoint_10999999","weights_sha256"),("geometry.757.model","vocabulary_sha256")):
            target=folder/filename
            url="https://huggingface.co/"+asset["checkpoint_mirror"]+"/resolve/"+asset["checkpoint_revision"]+"/"+filename
            urlretrieve(url,target)
            with target.open("rb") as data:
                if hashlib.file_digest(data,"sha256").hexdigest()!=asset[field]:
                    raise ValueError("The published checkpoint or vocabulary checksum differs")
        subprocess.run([str(agpy),str(SOURCE/"pipeline/ag1_slim_ckpt.py"),str(folder)],cwd=SOURCE,check=True)
        print("Prepared published weights and verified both source revisions.")
    ''')
    position=reference["cells"].index(cells["dependencies"])+1
    reference["cells"].insert(position,assets)
    reference["metadata"]["zpd"]["benchmark_plan"]=plan
    for c in reference["cells"]:
        if c["cell_type"]=="code": ast.parse("".join(c["source"]))
    return reference


if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(build(),ensure_ascii=False,indent=2)+"\n")
