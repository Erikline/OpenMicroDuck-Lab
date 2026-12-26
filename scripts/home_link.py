"""Supported voice session bridge. No shell or model input reaches robotd."""
import argparse
import os
from pathlib import Path
import socket
import subprocess
import time

root = Path('/run/user') / str(os.getuid())
home_path = str(root / 'openmd-home-once.sock')
actions_path = str(root / 'openmd-actions-once.sock')

RELEASE_WORDS = ('放松', '停止', '停下', '暂停', '不要')
ACTION_CODES = {
    '站立': b'S',
    '起身': b'U',
    '站起来': b'U',
    '走路': b'W',
    '坐下': b'C',
    '左脚踢球': b'L',
    '右脚踢球': b'K',
    '拾取': b'P',
    '捡起': b'P',
    '翻滚': b'O',
    '前滚翻': b'O',
    '行走恢复': b'U',
    '跌倒恢复': b'U',
}


class Link:
    def __init__(self):
        self.conn = None
        self.target = None

    def send(self, code):
        try:
            if self.conn is None:
                if code != b'.':
                    return False
                if os.path.exists(actions_path):
                    target = actions_path
                elif os.path.exists(home_path):
                    target = home_path
                else:
                    return False
                self.conn = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)
                self.conn.settimeout(0.03)
                self.conn.connect(target)
                self.target = target
            self.conn.sendall(code)
            return True
        except OSError:
            if self.conn is not None:
                self.conn.close()
            self.conn = None
            self.target = None
            return False

    def command(self, text, confidence):
        clean = ''.join(text.split()).strip('。！？')
        if clean in RELEASE_WORDS:
            return self.send(b'R')
        if (root / 'agnes-speaking').exists():
            return False
        if self.target == actions_path:
            code = ACTION_CODES.get(clean)
            if code and confidence >= 0.75:
                return self.send(code)
            return False
        if clean == '站立' and confidence >= 0.90:
            return self.send(b'H')
        return False


def serve_home():
    from stand_router import preview
    folder = Path.home() / 'openmd-calibration'
    os.umask(0o077)
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as server:
        server.bind(home_path)
        try:
            server.listen(1)
            server.settimeout(5)
            conn, _ = server.accept()
        finally:
            if os.path.exists(home_path):
                os.unlink(home_path)
    with conn:
        conn.settimeout(1)
        deadline = time.monotonic() + 75
        print('READY one HOME', flush=True)
        while time.monotonic() < deadline:
            code = conn.recv(4)
            if code == b'.':
                continue
            if code != b'H':
                return
            ok = preview() == 'straight'
            conn.setblocking(False)
            try:
                while True:
                    if conn.recv(4) != b'.':
                        return
            except BlockingIOError:
                pass
            conn.settimeout(1)
            if ok and time.monotonic() < deadline:
                break
            print('Not armed. Waiting for a new command.', flush=True)
        else:
            return
        conn.setblocking(False)
        try:
            while True:
                if conn.recv(4) != b'.':
                    return
        except BlockingIOError:
            pass
        conn.settimeout(1)
        with subprocess.Popen(
            ['/usr/bin/python3', 'voice_home_guarded.py'],
            cwd=folder, stdin=subprocess.PIPE, bufsize=0,
        ) as child:
            end = time.monotonic() + 18
            try:
                while child.poll() is None and time.monotonic() < end:
                    code = conn.recv(4)
                    if code not in (b'.', b'H'):
                        break
                    child.stdin.write(b'.')
            finally:
                if child.poll() is None:
                    try:
                        child.stdin.write(b'R')
                    except BrokenPipeError:
                        pass
                child.stdin.close()


def serve_actions(duration=1800.0, fake=False):
    folder = Path.home() / 'openmd-calibration'
    os.umask(0o077)
    if os.path.exists(actions_path):
        os.unlink(actions_path)
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as server:
        server.bind(actions_path)
        try:
            server.listen(1)
            server.settimeout(6)
            conn, _ = server.accept()
        finally:
            if os.path.exists(actions_path):
                os.unlink(actions_path)
    with conn:
        conn.settimeout(1)
        cmd = ['/usr/bin/python3', '-u', 'voice_actions_guarded.py', '--duration', str(duration)]
        if fake:
            cmd.append('--fake')
        print('CONNECTED actions session, starting guarded runner (Ctrl+C to exit)', flush=True)
        with subprocess.Popen(cmd, cwd=folder, stdin=subprocess.PIPE, bufsize=0) as child:
            try:
                while child.poll() is None:
                    try:
                        code = conn.recv(4)
                    except socket.timeout:
                        continue
                    if not code:
                        break
                    try:
                        child.stdin.write(code)
                        child.stdin.flush()
                    except (BrokenPipeError, OSError):
                        break
            except KeyboardInterrupt:
                pass
            finally:
                if child.poll() is None:
                    try:
                        child.stdin.write(b'Q')
                        child.stdin.flush()
                    except (BrokenPipeError, OSError):
                        pass
                if child.stdin is not None:
                    child.stdin.close()
                child.wait(timeout=10)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--actions', action='store_true', help='Serve multi-action supported voice session')
    parser.add_argument('--fake', action='store_true', help='Use isolated robotd --fake (actions mode)')
    parser.add_argument('--duration', type=float, default=60.0, help='Max session seconds (actions mode)')
    args = parser.parse_args()
    if args.actions:
        serve_actions(duration=args.duration, fake=args.fake)
    else:
        serve_home()
