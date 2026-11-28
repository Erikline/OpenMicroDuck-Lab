from pathlib import Path
import torch, json, math, hashlib
from tensorboard.backend.event_processing.event_accumulator import EventAccumulator
p, = Path('logs/rsl_rl/openmd_velocity').glob('*smoke_a100_64x5_s42')
e=EventAccumulator(str(p),size_guidance={'scalars':0});e.Reload()
scalars={tag:[[s.step,s.value] for s in e.Scalars(tag)] for tag in e.Tags()['scalars']}
Path('../receipts/scalars.json').write_text(json.dumps(scalars, indent=2))
print('run',p)
for tag,vals in scalars.items():
 if any(k in tag.lower() for k in ['loss/', 'mean_reward','mean_episode','nan_state','fps']): print(tag,vals)
assert scalars and all(math.isfinite(v) for vs in scalars.values() for _,v in vs)
assert any({s for s,v in vs}==set(range(5)) for k,vs in scalars.items() if k.startswith('Loss/'))
for pt in sorted(p.glob('model_*.pt')):
 data=torch.load(pt,map_location='cpu',weights_only=False)
 def tensors(o):
  if torch.is_tensor(o): yield o
  elif isinstance(o,dict):
   for v in o.values(): yield from tensors(v)
  elif isinstance(o,(list,tuple)):
   for v in o: yield from tensors(v)
 ts=list(tensors(data))
 assert ts and all(torch.isfinite(x).all() for x in ts)
 print(pt.name,pt.stat().st_size,hashlib.sha256(pt.read_bytes()).hexdigest(),data.keys(),len(ts))
assert (p/'model_4.pt').exists()
print('files', [str(x.relative_to(p)) for x in p.rglob('*') if x.is_file()])
