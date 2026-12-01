"""Browse recorded closed-loop trials from published OpenMD policies."""
import base64
import json
import os
from pathlib import Path
import time
import mujoco
import numpy as np
import viser
from mjviser import ViserMujocoScene

base = Path(__file__).resolve().parent
catalog = base / "catalog"
model = mujoco.MjModel.from_binary_path(str(base.parent / "replay-smoke/scene.mjb"))
data = mujoco.MjData(model)
server = viser.ViserServer(host=os.getenv("GALLERY_HOST", "127.0.0.1"), port=18760,
                           label="OpenMicroDuck · 策略回放")
scene = ViserMujocoScene(server, model, 1)
scene.camera_tracking_enabled = False
server.initial_camera.look_at = (.02, 0, .02)
server.initial_camera.position = (.22, -.56, .19)

def available():
    paths = sorted(catalog.glob("*/policy.json"), reverse=True)
    return {json.loads(p.read_text())["label"]: p.parent for p in paths}

skill_names = dict(standup="倒地起身", sitstand="坐站", walk="行走", groundpick="地面拾取",
                   rightkick="右脚踢球", leftkick="左脚踢球", roulade="前滚翻", velstand="行走与恢复")
video_root = base.parent / "runs/flat_1024_s42_10000"
pending = "等待该策略的回放"

def recorded_weights():
    groups = {label: {} for label in skill_names.values()}
    folders = {**skill_names, "sitstand_15000": skill_names["sitstand"]}
    for folder, label in folders.items():
        for video in (video_root / folder).glob("update_*.mp4"):
            count = video.stem.removeprefix("update_")
            policy = video.with_suffix(".onnx")
            if count.isdecimal() and policy.is_file():
                groups[label][int(count)] = video
    return {label: {path.with_suffix(".onnx").name: path for _, path in sorted(files.items())}
            for label, files in groups.items()}


official_names = {"sitstand": "sitstand", "walk": "walk", "groundpick": "ground_pick",
                  "rightkick": "kick_right", "roulade": "roulade", "velstand": "stand"}


def replay_choices():
    groups = recorded_weights()
    for skill, name in official_names.items():
        path = base.parent / "runs/official-b68c608" / skill / "update_official.mp4"
        if path.is_file() and path.with_suffix(".onnx").is_file():
            groups[skill_names[skill]][f"OpenMD_{name}.onnx · 官方录像"] = path
    for label, folder in available().items():
        groups["行走"][f"{label} · 三维回放"] = folder
    return groups


groups = replay_choices()
policy_type = server.gui.add_dropdown("策略类型", options=tuple(groups), initial_value="行走")
walk_options = tuple(groups["行走"]) or (pending,)
default_walk = next((name for name in walk_options if name.endswith("三维回放")), walk_options[0])
weights = server.gui.add_dropdown("权重文件", options=walk_options, initial_value=default_walk)
screen = server.gui.add_html("")
trial = server.gui.add_dropdown("试验", options=("1", "2", "3"))
follow = server.gui.add_checkbox("跟随小鸭子", initial_value=True)
playing = server.gui.add_checkbox("循环播放", initial_value=True)
speed = server.gui.add_dropdown("播放速度", options=("0.25", "0.5", "1"), initial_value="0.5")
frame = server.gui.add_slider("控制步", min=0, max=200, step=1, initial_value=0)
status = server.gui.add_markdown("")

last_video = None
last = None
refresh = 0
while True:
    if time.monotonic() >= refresh:
        groups = replay_choices()
        refresh = time.monotonic() + 5
    choices = groups[policy_type.value]
    options = tuple(choices) or (pending,)
    if weights.options != options:
        weights.options = options
    path = choices.get(weights.value)
    interactive = path is not None and path.is_dir()
    for control in (trial, follow, playing, speed, frame, status):
        if control.visible != interactive:
            control.visible = interactive
    if not interactive:
        if path != last_video:
            if path:
                encoded = base64.b64encode(path.read_bytes()).decode("ascii")
                screen.content = f'<video controls autoplay muted loop playsinline style="width:100%" src="data:video/mp4;base64,{encoded}"></video>'
            else:
                screen.content = ""
        last_video = path
        last = None
        time.sleep(.1)
        continue
    if last_video is not None:
        screen.content = ""
        last_video = None
    key = (weights.value, int(trial.value))
    if key != last:
        folder = path
        q = np.load(folder / f"episode-{key[1]}.npy")
        row = json.loads((folder / "results.json").read_text())[key[1]-1]
        frame.value = 0
        frame.max = len(q) - 1
        last = key
    i = min(frame.value, len(q) - 1)
    data.qpos[:] = q[i]
    data.qpos[:2] -= q[0, :2]
    mujoco.mj_forward(model, data)
    scene.camera_tracking_enabled = follow.value
    scene.update_from_mjdata(data)
    ending = "达到跌倒判据" if "fell_over" in row["end"] else "观察结束"
    status.content = (f"前进指令 **0.20 m/s** · **{i*.02:.2f} / {row['seconds']:.2f} 秒**"
                      + (f" · {ending}" if i == len(q)-1 else ""))
    if not server.get_clients():
        time.sleep(.5)
        continue
    time.sleep(.45 if i == len(q)-1 else .02/float(speed.value))
    if playing.value and frame.value == i and key == (weights.value,int(trial.value)):
        frame.value = (i+1) % len(q)
