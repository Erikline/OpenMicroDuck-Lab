"""Run the selected OpenMD ONNX policy and stream its MuJoCo poses to Viser."""
import json
import logging
import multiprocessing
import os
from pathlib import Path
import sys
import tempfile
import time

import mujoco
import numpy as np
import viser
from mjviser import ViserMujocoScene

BASE = Path(__file__).resolve().parent
ROOT = next(parent for parent in BASE.parents if (parent / "scripts/train_flat_skills.py").is_file())
sys.path.insert(0, str(ROOT / "scripts"))
from train_flat_skills import TASKS

SKILLS = dict(standup="倒地起身", sitstand="坐站", walk="行走", groundpick="地面拾取",
              rightkick="右脚踢球", leftkick="左脚踢球", roulade="前滚翻", velstand="行走与恢复")
OFFICIAL = dict(sitstand="sitstand", walk="walk", groundpick="ground_pick",
                rightkick="kick_right", roulade="roulade", velstand="stand")
COMMUNITY = {
    "standup": "DuckBuddy · HD-1910 起身 · 9997",
    "leftkick": "Pollen Robotics · 左踢 · 原版跨机型",
}


def available():
    runs = ROOT / "runs"
    groups = {}
    for skill in SKILLS:
        stages = {}
        folders = [skill, "sitstand_15000"] if skill == "sitstand" else [skill]
        for folder in folders:
            for path in (runs / "flat_1024_s42_10000" / folder).glob("update_*.onnx"):
                count = path.stem.removeprefix("update_")
                if count.isdecimal():
                    stages[int(count)] = path
        choices = {path.name: path for _, path in sorted(stages.items(), reverse=True)}
        official = runs / "official-b68c608" / skill / "update_official.onnx"
        if skill in OFFICIAL and official.is_file():
            choices[f"官方 · OpenMD_{OFFICIAL[skill]}.onnx"] = official
        community = runs / "community-duckbuddy-da1db35" / skill / "update_community.onnx"
        if skill in COMMUNITY and community.is_file():
            choices[COMMUNITY[skill]] = community
        groups[SKILLS[skill]] = choices
    for meta in sorted((BASE / "catalog").glob("*/policy.json"), reverse=True):
        policy = meta.with_name("policy.onnx")
        info = json.loads(meta.read_text())
        if policy.is_file() and ("updates" in info or not (runs / "official-b68c608/walk/update_official.onnx").is_file()):
            groups["行走"][info["label"]] = policy
    return groups


def simulate(skill, path, binary, output):
    """Keep Warp and its CUDA allocations in a disposable child process."""
    try:
        import onnxruntime as ort
        import torch
        from mjlab.envs import ManagerBasedRlEnv
        from mjlab.tasks.registry import load_env_cfg
        import mjlab_microduck.tasks  # register the OpenMD tasks

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 1
        session = ort.InferenceSession(str(path), opts, providers=["CPUExecutionProvider"])
        input_name = session.get_inputs()[0].name
        cfg = load_env_cfg(TASKS[skill], play=True)
        cfg.seed = 42
        cfg.scene.num_envs = 1
        cfg.auto_reset = False
        if skill == "standup":
            cfg.curriculum.pop("ground_state_mix", None)
            cfg.events["set_ground_state"].params.update(
                standing_prob=0., sitting_prob=0., face_down_prob=1., face_up_prob=0.)
        if skill == "walk":
            cfg.events.pop("push_robot", None)
            cfg.curriculum.pop("standing_envs", None)
            cmd = cfg.commands["twist"]
            cmd.ranges.lin_vel_x = (.2, .2)
            cmd.ranges.lin_vel_y = cmd.ranges.ang_vel_z = (0., 0.)
            cmd.heading_command = False
            cmd.ranges.heading = None
            cmd.rel_standing_envs = cmd.rel_heading_envs = cmd.rel_world_envs = 0.
            cmd.rel_forward_envs = cmd.rel_turn_in_place_envs = 0.
            cmd.resampling_time_range = (1e9, 1e9)
            for name in ("head_pose", "body_pose"):
                cfg.curriculum.pop(f"{name}_range", None)
                pose = cfg.commands[name]
                pose.ranges = tuple((0., 0.) for _ in pose.ranges)
                pose.zero_command_prob = 1.
        env = ManagerBasedRlEnv(cfg=cfg, device="cuda:0")
        try:
            mujoco.mj_saveModel(env.sim.mj_model, str(binary))
            output.send(("model", None))
            episode = 0
            with torch.inference_mode():
                while True:
                    episode += 1
                    obs, _ = env.reset()
                    step = 0
                    done = False
                    while True:
                        tick = time.monotonic()
                        data = env.sim.data
                        qpos = data.qpos[0].cpu().numpy()
                        mocap = (data.mocap_pos[0].cpu().numpy(), data.mocap_quat[0].cpu().numpy()) if env.sim.mj_model.nmocap else None
                        output.send(("frame", (episode, step, step * env.step_dt, qpos, mocap)))
                        if done:
                            time.sleep(.5)
                            break
                        action, = session.run(None, {input_name: obs["actor"].cpu().numpy()})
                        if not np.isfinite(action).all():
                            raise ValueError("ONNX 输出含非有限数值")
                        obs, _, terminated, truncated, _ = env.step(torch.from_numpy(action).to(env.device))
                        done = (terminated | truncated).item()
                        step += 1
                        time.sleep(max(0., tick + env.step_dt - time.monotonic()))
        finally:
            env.close()
    except Exception as exc:
        logging.exception("Policy simulation failed for %s", path)
        output.send(("error", f"{type(exc).__name__}: {exc}"))
    finally:
        output.close()


def main():
    server = viser.ViserServer(host=os.getenv("GALLERY_HOST", "127.0.0.1"), port=18760,
                               label="OpenMicroDuck · 实时仿真")
    server.initial_camera.look_at = (.02, 0, .02)
    server.initial_camera.position = (.22, -.56, .19)
    groups = available()
    pending = "等待权重导出"
    types = server.gui.add_dropdown("策略类型", options=tuple(groups), initial_value="行走")
    options = tuple(groups["行走"]) or (pending,)
    default = next((label for label in options if label.startswith("官方")), options[0])
    weights = server.gui.add_dropdown("权重文件", options=options, initial_value=default)
    follow = server.gui.add_checkbox("跟随小鸭子", initial_value=True)
    restart = server.gui.add_button("从头运行")
    status = server.gui.add_markdown("等待连接")
    generation = 0

    @restart.on_click
    def _(_event):
        nonlocal generation
        generation += 1

    context = multiprocessing.get_context("spawn")
    active = worker = pipe = scene = None
    refresh = 0.
    skill_ids = {label: key for key, label in SKILLS.items()}
    with tempfile.TemporaryDirectory(prefix="openmd-viewer-") as temp:
        binary = Path(temp) / "scene.mjb"
        while True:
            if time.monotonic() >= refresh:
                groups = available()
                refresh = time.monotonic() + 5
            label = types.value
            choices = groups[label]
            options = tuple(choices) or (pending,)
            if weights.options != options:
                weights.options = options
            path = choices.get(weights.value)
            selected = (skill_ids[label], path, generation) if path and server.get_clients() else None
            if active != selected:
                if worker is not None:
                    worker.terminate()
                    worker.join()
                    pipe.close()
                    worker = None
                server.scene.reset()
                scene = None
                active = selected
                if selected:
                    pipe, sender = context.Pipe(duplex=False)
                    worker = context.Process(target=simulate, args=(*selected[:2], binary, sender), daemon=True)
                    worker.start()
                    sender.close()
                    status.content = f"正在加载{label} · {path.name}"
            if selected is None:
                status.content = pending if not path else "等待连接"
            if worker is not None and pipe.poll(.01):
                try:
                    kind, payload = pipe.recv()
                except EOFError:
                    kind, payload = "error", f"仿真进程已退出（{worker.exitcode}）"
                if kind == "model":
                    model = mujoco.MjModel.from_binary_path(str(binary))
                    data = mujoco.MjData(model)
                    scene = ViserMujocoScene(server, model, 1)
                elif kind == "error":
                    status.content = f"加载或运行失败 · {payload}。可点击“从头运行”重试。"
                    worker.join()
                    pipe.close()
                    worker = None
                elif kind == "frame":
                    episode, step, seconds, qpos, mocap = payload
                    data.qpos[:] = qpos
                    if mocap is not None:
                        data.mocap_pos[:], data.mocap_quat[:] = mocap
                    mujoco.mj_forward(model, data)
                    scene.camera_tracking_enabled = follow.value
                    scene.update_from_mjdata(data)
                    if step % 5 == 0:
                        status.content = f"第 {episode} 回合 · 第 {step} 步 · {seconds:.2f} 秒"
            else:
                time.sleep(.04)


if __name__ == "__main__":
    main()
