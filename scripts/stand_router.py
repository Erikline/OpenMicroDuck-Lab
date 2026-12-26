"""Read-only voice pose preview. Never writes servo registers."""
import fcntl, hashlib, json, math, os, struct, subprocess, sys, time
from pathlib import Path

SHA = '232797907762f854e79e9601b75725db51b3a90c04c37510057ee761c1019ea4'
MODEL = Path.home()/'openmd-policies/candidates/standup/update_10000.onnx'


def decode(raw):
    a,b,d,x,y,z = struct.unpack('<hhh3e',raw[:12])
    w = math.sqrt(1-x*x-y*y-z*z)
    return [2*(x*x+y*y)-1,-2*(y*z+w*x),2*(x*z-w*y)], [v*.0175 for v in (d,b,-a)]


def classify(g, angles):
    left, right = angles[23], -angles[13]
    if abs(g[0]) > .87:
        return 'horizontal'
    if g[2] < -.94 and abs(left-right) > 18:
        return "uneven"
    if g[2] < -.94 and abs(left-right) <= 18:
        if max(map(abs,angles.values())) < 38:
            return 'straight'
        if 50 <= min(left,right) and max(left,right) <= 150:
            return 'fold'
    return 'unclear'


def sample():
    sys.path.insert(0,str(Path.home()/'openmd-calibration'))
    import calibrate_legs as c
    frames = []
    with open(f'/run/user/{os.getuid()}/openmd-bus.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (subprocess.getoutput('systemctl is-active robotd') != 'inactive'
                or subprocess.run(['pgrep','-x','robotd'],stdout=subprocess.DEVNULL).returncode != 1):
            raise RuntimeError('bus busy')
        with c.serial.Serial('/dev/ttyS2',1000000,timeout=.03,write_timeout=.3,exclusive=True) as port:
            for i in range(3):
                if i:
                    time.sleep(.06)
                g,v = decode(c.transact(port,200,2,[56,15],17))
                if not (.98 < math.hypot(*g) < 1.02 and math.hypot(*v) < 10):
                    raise ValueError('IMU unstable')
                angles = {}
                for j in [*range(20,25),*range(10,15)]:
                    row = c.snapshot(port,j)
                    if row['torque'] or not 0 <= row['position'] < 4096:
                        raise ValueError(f'joint {j} busy or invalid')
                    angles[j] = 180-row['position']*360/4096
                frames.append((g,angles))
    for gravity,q in frames:
        if math.dist(gravity,g) > .06 or any(abs(q[j]-angles[j]) > 3 for j in q):
            raise ValueError('pose changing')
    poses = {classify(*frame) for frame in frames}
    pose = poses.pop() if len(poses)==1 else 'unclear'
    candidate = None
    if pose in ('horizontal','fold'):
        if hashlib.sha256(MODEL.read_bytes()).hexdigest() != SHA:
            raise ValueError('model hash mismatch')
        candidate = str(MODEL)
    elif pose == 'straight':
        candidate = 'HOME'
    print(json.dumps(dict(pose=pose,gravity=g,knees=[angles[23],angles[13]],
                          candidate=candidate,actuation=False)),flush=True)
    return pose


def preview():
    try:
        return sample()
    except Exception as exc:
        print('preview unavailable',repr(exc),flush=True)
        return 'unclear'


if __name__ == '__main__':
    preview()
