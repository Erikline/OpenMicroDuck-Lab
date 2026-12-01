"""Run the eight flat OpenMD skills sequentially using the upstream trainer."""
import argparse
import fcntl
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path("/home/students/user/myf/OpenMicroDuck-Lab")
OUT = ROOT / "runs" / "flat_1024_s42_10000"
TASKS = {
    "standup": "Mjlab-StandUp-Flat-OpenMD",
    "sitstand": "Mjlab-SitStand-Flat-OpenMD",
    "walk": "Mjlab-Velocity-Flat-Backlash-OpenMD",
    "groundpick": "Mjlab-GroundPick-Flat-OpenMD",
    "rightkick": "Mjlab-BallKick-Flat-OpenMD-Right",
    "leftkick": "Mjlab-BallKick-Flat-OpenMD-Left",
    "roulade": "Mjlab-Roulade-Flat-OpenMD",
    "velstand": "Mjlab-VelStand-Flat-Backlash-OpenMD",
}
MILESTONES = (100, 1000, 10000)


def train(skill):
    from mjlab.scripts.train import TrainConfig, run_train
    from mjlab.tasks.registry import load_runner_cls
    from mjlab.rl.exporter_utils import attach_metadata_to_onnx, get_base_metadata

    task = TASKS[skill]
    cfg = TrainConfig.from_task(task)
    cfg.env.scene.num_envs = 1024
    cfg.agent.seed = 42
    cfg.agent.logger = "tensorboard"
    cfg.agent.max_iterations = MILESTONES[-1]
    cfg.agent.save_interval = 1  # Check the milestone filter after each update.
    dest = OUT / skill
    if skill == "velstand":
        for key, source in (("checkpoint_path", "standup"), ("anchor_checkpoint_path", "walk")):
            teacher = OUT / source / "model_9999.pt"
            if not teacher.is_file():
                raise FileNotFoundError(teacher)
            cfg.agent.algorithm.bc_cfg[key] = str(teacher)
    runner = load_runner_cls(task)
    upstream_save = runner.save

    def save(self, path, infos=None):
        updates = self.current_learning_iteration + 1
        if updates in MILESTONES:
            upstream_save(self, path, infos)
            filename = f"update_{updates}.onnx"
            self.export_policy_to_onnx(str(dest), filename)
            metadata = get_base_metadata(self.env.unwrapped, run_path=str(path))
            metadata["task_id"] = task
            attach_metadata_to_onnx(str(dest / filename), metadata)

    runner.save = save
    run_train(task, cfg, dest)


def queue():
    failures = []
    for skill in TASKS:
        dest = OUT / skill
        if (dest / "complete").exists():
            continue
        dest.mkdir(parents=True, exist_ok=True)
        if any(dest.glob("model_*.pt")):
            failures.append(skill)
            print(f"Preserved incomplete run: {dest}", flush=True)
            continue
        command = [sys.executable, str(Path(__file__).resolve()), skill]
        print("Starting", *command, flush=True)
        with (dest / "train.log").open("a") as log:
            rc = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT).returncode
        if rc == 0 and all((dest / f"update_{k}.onnx").is_file() and
                           (dest / f"model_{k-1}.pt").is_file() for k in MILESTONES):
            (dest / "complete").touch()
        else:
            failures.append(skill)
        print(f"Finished {skill}, exit={rc}", flush=True)
    if failures:
        sys.exit(f"Inspect incomplete skills: {failures}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill", choices=["all", *TASKS])
    args = parser.parse_args()
    os.chdir(ROOT / "microduck_rl")
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
    os.environ.update(MUJOCO_GL="egl", WANDB_MODE="offline",
                      PYTHONUNBUFFERED="1", OMP_NUM_THREADS="4")
    if args.skill == "all":
        queue()
    else:
        dest = OUT / args.skill
        dest.mkdir(parents=True, exist_ok=True)
        with (dest / ".train.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if not (dest / "complete").exists():
                if any(dest.glob("model_*.pt")):
                    raise RuntimeError(f"Existing partial checkpoints in {dest}")
                train(args.skill)
                for k in MILESTONES:
                    for name in (f"model_{k-1}.pt", f"update_{k}.onnx"):
                        if not (dest / name).is_file():
                            raise FileNotFoundError(dest / name)
                (dest / "complete").touch()
