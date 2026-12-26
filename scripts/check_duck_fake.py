"""Exercise isolated fake robotd only. No production socket or serial bus."""
import json, socket, subprocess as sp, tempfile, time
from pathlib import Path
home = Path.home()
cfg = Path('/etc/robot/robotd.toml').read_text()
for slot, model in [('kick_left',home/'openmd-policies/candidates/leftkick/update_10000.onnx'),
                    ('ground_pick',Path('/opt/robot/policies/trials/ground-pick-c3eff49a-20261027/ground_pick.onnx'))]:
    assert model.is_file() and f'{slot} = "none"' in cfg
    cfg = cfg.replace(f'{slot} = "none"',f'{slot} = "{model}"')
cfg = cfg.replace('/dev/ttyS2','/dev/null')
assert '/dev/tty' not in cfg
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)
    sock=str(p/'fake.sock')
    (p/'fake.toml').write_text(cfg)
    for skill in ['sit','walk','kick-left','kick-right','ground-pick','roulade']:
        with open(p/'log','w') as log:
            proc=sp.Popen(['/opt/robot/daemon/current/bin/robotd','--fake','--port','/dev/null','--params',str(p/'fake.toml'),'--socket',sock],stdout=log,stderr=log)
            try:
                for i in range(80):
                    if proc.poll() is not None: raise RuntimeError((p/'log').read_text()[-500:])
                    if Path(sock).exists(): break
                    time.sleep(.1)
                with socket.socket(socket.AF_UNIX) as s:
                    s.settimeout(4)
                    s.connect(sock)
                    f=s.makefile('rb')
                    def call(method,**params):
                        s.sendall((json.dumps(dict(jsonrpc='2.0',id=1,method=method,params=params))+'\n').encode())
                        return json.loads(f.readline())
                    print(skill,call('robot.init'),flush=True)
                    time.sleep(2.4)
                    print(call('robot.enable',on=True),flush=True)
                    time.sleep(.4)
                    if skill=='walk':
                        print(call('robot.move',vx=.08,vy=0.,vyaw=0.),flush=True)
                    else:
                        r=sp.run(['robotctl','--robot-socket',sock,'robot','do',skill],capture_output=True,text=True,timeout=4)
                        print(r.returncode,(r.stdout+r.stderr)[:200],flush=True)
                    time.sleep(.4)
            finally:
                proc.terminate()
                proc.wait(timeout=5)
                Path(sock).unlink(missing_ok=True)
                print((p/'log').read_text()[-200:],flush=True)
