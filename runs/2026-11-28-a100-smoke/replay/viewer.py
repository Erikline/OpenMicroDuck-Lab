import json
import time
from pathlib import Path
import mujoco
import numpy as np
import viser
from mjviser import ViserMujocoScene

d=Path(__file__).resolve().parent
rows=json.loads((d/"results.json").read_text())
tracks=[np.load(d/f"episode-{r['episode']}.npy") for r in rows]
model=mujoco.MjModel.from_binary_path(str(d/"scene.mjb"))
data=mujoco.MjData(model)
server=viser.ViserServer(host="127.0.0.1",port=18759,label="OpenMD · PPO 5")
scene=ViserMujocoScene(server,model,1)
scene.camera_tracking_enabled=False
# Display each trial in a common horizontal frame for easy camera inspection.
server.initial_camera.look_at=(.06,0,.11)
server.initial_camera.position=(.24,-.56,.28)
trial=server.gui.add_dropdown("试验",options=("1","2","3"),initial_value="1")
run=server.gui.add_checkbox("循环播放",initial_value=True)
rate=server.gui.add_dropdown("速度",options=("0.25","0.5","1"),initial_value="0.5")
frame=server.gui.add_slider("控制步",min=0,max=len(tracks[0])-1,step=1,initial_value=0)
status=server.gui.add_markdown("")
last=None
while True:
    idx=int(trial.value)-1
    q=tracks[idx]
    if last!=idx:
        frame.value=0
        frame.max=len(q)-1
        last=idx
    i=min(frame.value,len(q)-1)
    data.qpos[:]=q[i]
    data.qpos[:2]-=q[0,:2]
    mujoco.mj_forward(model,data)
    scene.update_from_mjdata(data)
    status.content=f"前进指令 **0.20 m/s** · 仿真时间 **{i*.02:.2f} s** / {rows[idx]['seconds']:.2f} s"+(" · **达到跌倒判据**" if i==len(q)-1 else "")
    if not server.get_clients():
        time.sleep(.2)
        continue
    time.sleep(.45 if i==len(q)-1 else .02/float(rate.value))
    if run.value and frame.value==i and int(trial.value)-1==idx:
        frame.value=(i+1)%len(q)

