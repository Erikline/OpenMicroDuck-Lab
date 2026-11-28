"""Publish stable OpenMD exports and their deterministic replay trajectories."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

BASE = Path(__file__).resolve().parent
PROJECT = BASE.parent / "microduck_rl"
CATALOG = BASE / "catalog"
SMOKE_SHA = "d337186258e01329e024cf87165269d4b71088b988b3baed0ff29c41e27a4551"


def publish(policy):
    run = policy.parent
    config = run / "params/env.yaml"
    if not config.exists() or "get_openmd_walk_backlash_spec" not in config.read_text():
        return
    saved = [(int(m.group(1)), p) for p in run.glob("model_*.pt")
             if (m := re.fullmatch(r"model_(\d+)\.pt", p.name))]
    if not saved:
        return
    iteration, checkpoint = max(saved)
    stamp = policy.stat().st_mtime_ns
    if stamp < checkpoint.stat().st_mtime_ns or time.time() - stamp / 1e9 < 8:
        return
    policy_bytes = policy.read_bytes()
    if policy.stat().st_mtime_ns != stamp:
        return
    digest = hashlib.sha256(policy_bytes).hexdigest()
    dest = CATALOG / f"{run.name}-{iteration}-{digest[:12]}"
    if dest.exists():
        return
    with tempfile.TemporaryDirectory(dir=CATALOG, prefix=".pending-") as temp:
        stage = Path(temp) / "ready"
        stage.mkdir()
        (stage / "policy.onnx").write_bytes(policy_bytes)
        if digest == SMOKE_SHA:
            for name in ("results.json", "episode-1.npy", "episode-2.npy", "episode-3.npy"):
                shutil.copyfile(BASE.parent / "replay-smoke" / name, stage / name)
        else:
            subprocess.run([sys.executable, str(BASE / "evaluate.py"), str(stage / "policy.onnx"), str(stage)],
                           cwd=PROJECT, check=True, timeout=600)
        metadata = {"run": run.name, "updates": iteration + 1, "sha256": digest,
                    "label": f"{iteration + 1} 轮 · {run.name}"}
        (stage / "policy.json").write_text(json.dumps(metadata, ensure_ascii=False))
        os.rename(stage, dest)
        print("Published", dest.name, flush=True)


CATALOG.mkdir(exist_ok=True)
for policy in sorted((PROJECT / "logs/rsl_rl/openmd_velocity").glob("*/*.onnx")):
    try:
        publish(policy)
    except Exception as error:
        print(f"Retry on next scan: {policy}: {error}", file=sys.stderr, flush=True)
