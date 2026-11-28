from pathlib import Path
import hashlib
import json
import numpy as np
import torch
import mujoco
import onnxruntime as ort
from mjlab.envs import ManagerBasedRlEnv
from mjlab.tasks.registry import load_env_cfg
import mjlab_microduck.tasks

out=Path(__file__).resolve().parent
policy,=Path("logs/rsl_rl/openmd_velocity/20261128-164010_smoke_a100_64x5_s42").glob("*.onnx")
assert hashlib.sha256(policy.read_bytes()).hexdigest()=="d337186258e01329e024cf87165269d4b71088b988b3baed0ff29c41e27a4551"
session=ort.InferenceSession(str(policy),providers=["CPUExecutionProvider"])
cfg=load_env_cfg("Mjlab-Velocity-Flat-Backlash-OpenMD",play=True)
cfg.seed=42
cfg.scene.num_envs=1
cfg.auto_reset=False
cfg.events.pop("push_robot",None)
cfg.curriculum.pop("standing_envs",None)
cmd=cfg.commands["twist"]
cmd.ranges.lin_vel_x=(0.2,0.2)
cmd.ranges.lin_vel_y=cmd.ranges.ang_vel_z=(0.,0.)
cmd.heading_command=False
cmd.ranges.heading=None
cmd.rel_standing_envs=cmd.rel_heading_envs=cmd.rel_world_envs=cmd.rel_forward_envs=cmd.rel_turn_in_place_envs=0.
cmd.resampling_time_range=(1e9,1e9)
for name in ("head_pose","body_pose"):
    cfg.curriculum.pop(f"{name}_range",None)
    pose=cfg.commands[name]
    pose.ranges=tuple((0.,0.) for _ in pose.ranges)
    pose.zero_command_prob=1.
env=ManagerBasedRlEnv(cfg=cfg,device="cuda:0")
dt=env.step_dt
assert abs(dt-.02)<1e-8
mujoco.mj_saveModel(env.sim.mj_model,str(out/"scene.mjb"),None)
results=[]
for episode in range(3):
    obs,_=env.reset()
    frames=[env.sim.data.qpos[0].cpu().numpy().copy()]
    reasons=[]
    for _ in range(200):
        x=obs["actor"].cpu().numpy()
        assert np.allclose(x[0,48:51],[.2,0,0],atol=1e-5)
        a,=session.run(None,{session.get_inputs()[0].name:x})
        assert np.isfinite(a).all()
        obs,_,term,trunc,_=env.step(torch.from_numpy(a).to("cuda:0"))
        frames.append(env.sim.data.qpos[0].cpu().numpy().copy())
        if (term|trunc).item():
            reasons=[k for k in env.termination_manager.active_terms if env.termination_manager.get_term(k).item()]
            break
    q=np.stack(frames)
    np.save(out/f"episode-{episode+1}.npy",q)
    delta=q[-1,:2]-q[0,:2]
    w,x,y,z=q[0,3:7]
    yaw=np.arctan2(2*(w*z+x*y),1-2*(y*y+z*z))
    results.append(dict(episode=episode+1,seconds=(len(q)-1)*dt,forward_m=float(delta@[np.cos(yaw),np.sin(yaw)]),end=reasons or ["window_end"]))
env.close()
(out/"results.json").write_text(json.dumps(results,indent=2))
print(results)
