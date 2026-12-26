"""Radxa endpoint. stdout carries PCM frames; stdin accepts WAV replies only."""
import base64, fcntl, os, select, socket, subprocess, sys, time
from pathlib import Path

root = Path('/run/user')/str(os.getuid())
path = root/'agnes-pcm.sock'
marker = root/'agnes-speaking'
lock = (root/'agnes-pcm.lock').open('a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
path.unlink(missing_ok=True)
marker.unlink(missing_ok=True)
os.umask(0o077)
with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
    sock.bind(str(path))
    try:
        while True:
            ready,_,_ = select.select([sock,sys.stdin.buffer],[],[])
            if sys.stdin.buffer in ready:
                data = sys.stdin.buffer.readline(2400000)
                if not data:
                    break
                marker.touch()
                try:
                    if data.strip():
                        rc = subprocess.run(['flock','-w','2',str(root/'openmd-battery-audio.lock'),
                                             'aplay','-q','-D','plughw:aic3104,0'],
                                            input=base64.b64decode(data),timeout=35).returncode
                        print('playback',rc,file=sys.stderr,flush=True)
                        time.sleep(.8)
                finally:
                    marker.unlink(missing_ok=True)
                while select.select([sock],[],[],0)[0]:
                    sock.recv(8192)
                print('RESET',flush=True)
            else:
                sys.stdout.buffer.write(base64.b64encode(sock.recv(8192))+b'\n')
    finally:
        path.unlink(missing_ok=True)
