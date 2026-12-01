"""Continue the 10k sit-stand checkpoint for 5000 additional updates."""
import os

from train_flat_skills import OUT, ROOT, TASKS


def main():
    os.chdir(ROOT / "microduck_rl")
    from mjlab.scripts.train import TrainConfig, run_train
    from mjlab.tasks.registry import load_runner_cls
    from mjlab.rl.exporter_utils import attach_metadata_to_onnx, get_base_metadata
    from render_flat_skill import record

    task = TASKS["sitstand"]
    dest = OUT / "sitstand_15000"
    dest.mkdir(exist_ok=False)
    cfg = TrainConfig.from_task(task)
    cfg.env.scene.num_envs = 1024
    cfg.agent.seed = 42
    cfg.agent.logger = "tensorboard"
    cfg.agent.resume = True
    cfg.agent.load_run = "^sitstand$"
    cfg.agent.load_checkpoint = "model_9999.pt"
    cfg.agent.max_iterations = 5000
    cfg.agent.save_interval = 1000
    runner = load_runner_cls(task)
    load = runner.load
    save = runner.save

    def resume(self, path, *args, **kwargs):
        result = load(self, path, *args, **kwargs)
        if self.current_learning_iteration != 9999:
            raise ValueError(f"Unexpected parent iteration: {self.current_learning_iteration}")
        self.current_learning_iteration += 1
        return result

    def checkpoint(self, path, infos=None):
        save(self, path, infos)
        if self.current_learning_iteration == 14999:
            filename = "update_15000.onnx"
            self.export_policy_to_onnx(str(dest), filename)
            meta = get_base_metadata(self.env.unwrapped, run_path=str(path))
            meta["task_id"] = task
            attach_metadata_to_onnx(str(dest / filename), meta)

    runner.load = resume
    runner.save = checkpoint
    run_train(task, cfg, dest)
    record("sitstand", 15000, folder=dest, annotate=True)


if __name__ == "__main__":
    main()
