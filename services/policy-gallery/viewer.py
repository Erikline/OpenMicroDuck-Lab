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

entries = available()
if not entries:
    raise RuntimeError("Waiting for the first complete policy replay")
weights = server.gui.add_dropdown("训练权重", options=tuple(entries))
trial = server.gui.add_dropdown("试验", options=("1", "2", "3"))
follow = server.gui.add_checkbox("跟随小鸭子", initial_value=True)
playing = server.gui.add_checkbox("循环播放", initial_value=True)
speed = server.gui.add_dropdown("播放速度", options=("0.25", "0.5", "1"), initial_value="0.5")
frame = server.gui.add_slider("控制步", min=0, max=200, step=1, initial_value=0)
status = server.gui.add_markdown("")
skill_names = dict(standup="倒地起身", sitstand="坐站", walk="行走", groundpick="地面拾取",
                   rightkick="右脚踢球", leftkick="左脚踢球", roulade="前滚翻", velstand="行走与恢复")
video_root = base.parent / "runs/flat_1024_s42_10000"
pending = "等待第一个回放"
with server.gui.add_folder("八个动作 · 分阶段仿真录像"):
    videos = server.gui.add_dropdown("动作和更新次数", options=(pending,))
    screen = server.gui.add_html("")
video_paths = {}
last_video = None
last = None
refresh = 0
while True:
    if time.monotonic() >= refresh:
        video_paths = {f"{label} · {n} 次更新": path
                       for skill, label in skill_names.items() for n in (100, 1000, 10000)
                       if (path := video_root / skill / f"update_{n}.mp4").is_file()}
        options = tuple(video_paths) or (pending,)
        if videos.options != options:
            videos.options = options
        entries = available()
        if tuple(entries) != weights.options:
            weights.options = tuple(entries)
        refresh = time.monotonic() + 5
    if videos.value != last_video:
        path = video_paths.get(videos.value)
        if path:
            encoded = base64.b64encode(path.read_bytes()).decode("ascii")
            screen.content = f'<video controls loop playsinline style="width:100%" src="data:video/mp4;base64,{encoded}"></video>'
        last_video = videos.value
    key = (weights.value, int(trial.value))
    if key != last:
        folder = entries[key[0]]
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
