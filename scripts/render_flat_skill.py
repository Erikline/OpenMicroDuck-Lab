"""Record a seeded closed-loop rollout in the policy's own OpenMD play environment."""
import argparse
import os
from pathlib import Path

import imageio_ffmpeg
import mujoco
import numpy as np
import onnxruntime
import torch
from mjlab.envs import ManagerBasedRlEnv
from mjlab.tasks.registry import load_env_cfg

from train_flat_skills import MILESTONES, OUT, TASKS


def record(skill, updates, folder=None, annotate=False):
    folder = folder or OUT / skill
    session = onnxruntime.InferenceSession(str(folder / f"update_{updates}.onnx"),
                                           providers=["CPUExecutionProvider"])
    cfg = load_env_cfg(TASKS[skill], play=True)
    cfg.seed = 42
    cfg.scene.num_envs = 1
    cfg.auto_reset = False
    if skill == "standup":
        cfg.curriculum.pop("ground_state_mix", None)
        cfg.events["set_ground_state"].params.update(
            standing_prob=0., sitting_prob=0., face_down_prob=1., face_up_prob=0.)
    env = ManagerBasedRlEnv(cfg=cfg, device="cuda:0")
    model = env.sim.mj_model
    model.vis.global_.offwidth, model.vis.global_.offheight = 640, 384
    data = mujoco.MjData(model)
    camera = mujoco.MjvCamera()
    camera.distance, camera.elevation, camera.azimuth = .85, -19, 100
    temp = folder / f"update_{updates}.pending.mp4"
    writer = imageio_ffmpeg.write_frames(str(temp), (640, 384), fps=1/(2*env.step_dt),
                                         codec="libx264", output_params=["-movflags", "+faststart"])
    writer.send(None)
    try:
        obs, _ = env.reset()
        with mujoco.Renderer(model, 384, 640) as renderer:
            for step in range(1 + round(8/env.step_dt)):
                if step % 2 == 0:
                    data.qpos[:] = env.sim.data.qpos[0].cpu().numpy()
                    mujoco.mj_forward(model, data)
                    camera.lookat[:] = [*data.qpos[:2], .10]
                    renderer.update_scene(data, camera=camera)
                    pixels = renderer.render()
                    if annotate:
                        from PIL import Image, ImageDraw
                        image = Image.fromarray(pixels)
                        draw = ImageDraw.Draw(image)
                        command = "SIT" if obs["actor"][0, 48].item() > .5 else "STAND"
                        draw.rectangle((0, 0, 350, 24), fill="black")
                        draw.text((8, 5), f"{step * env.step_dt:.2f}s   {command}   base height {data.qpos[2]*100:.1f} cm", fill="white")
                        pixels = np.asarray(image)
                    writer.send(pixels)
                action, = session.run(None, {session.get_inputs()[0].name: obs["actor"].cpu().numpy()})
                if not np.isfinite(action).all():
                    raise ValueError("Nonfinite policy output")
                obs, _, terminated, truncated, _ = env.step(torch.from_numpy(action).to("cuda:0"))
                if (terminated | truncated).item():
                    break
    finally:
        writer.close()
        env.close()
    os.replace(temp, folder / f"update_{updates}.mp4")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill", choices=TASKS)
    parser.add_argument("updates", type=int, choices=MILESTONES)
    args = parser.parse_args()
    record(args.skill, args.updates)
