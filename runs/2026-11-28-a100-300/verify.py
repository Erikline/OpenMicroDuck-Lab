from pathlib import Path
import json, math, hashlib
import torch
from tensorboard.backend.event_processing.event_accumulator import EventAccumulator
p,=Path('logs/rsl_rl/openmd_velocity').glob('*walk_a100_1024x300_s42')
e=EventAccumulator(str(p),size_guidance={'scalars':0}); e.Reload()
rows={k:[(x.step,x.value) for x in e.Scalars(k)] for k in e.Tags()['scalars']}
assert set(s for s,v in rows['Loss/value'])==set(range(300))
assert all(math.isfinite(v) for arr in rows.values() for s,v in arr)
assert all(v==0 for _,v in rows['Episode_Termination/nan_state'])
for k in ['Loss/value','Loss/surrogate','Train/mean_reward','Train/mean_episode_length','Episode_Termination/nan_state']:
    print(k,rows[k][0],rows[k][-1])
def tensors(o):
    if torch.is_tensor(o): yield o
    elif isinstance(o,dict):
        for v in o.values(): yield from tensors(v)
    elif isinstance(o,(list,tuple)):
        for v in o: yield from tensors(v)
for pt in sorted(p.glob('*.pt')):
    ck=torch.load(pt,map_location='cpu',weights_only=False)
    assert all(torch.isfinite(x).all() for x in tensors(ck))
    print(pt.name,ck['iter'],hashlib.sha256(pt.read_bytes()).hexdigest())
