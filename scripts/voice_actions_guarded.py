"""Supported multi-action voice session runner with watchdog and auto-relax.

Supports --fake mode (isolated robotd --fake on /dev/null) for offline verification.
"""
import argparse
import datetime
import fcntl
import json
import math
import os
from pathlib import Path
import select
import signal
import socket
import subprocess
import sys
import tempfile
import time

UNIT = 'openmd-supported-actions-test'
REAL_SOCKET = '/run/openmd-official-test/robotd.sock'
ROBOTD = '/opt/robot/daemon/current/bin/robotd'

SKILL_CODES = {
    b'C': 'sit',
    b'L': 'kick-left',
    b'K': 'kick-right',
    b'P': 'ground-pick',
    b'O': 'roulade',
}

CODE_NAMES = {
    b'S': 'stand_static',
    b'U': 'standup_policy',
    b'W': 'walk',
    b'H': 'home',
    b'R': 'relax',
    **SKILL_CODES,
}


def interrupted(signum, frame):
    raise KeyboardInterrupt(f'Signal {signum}')


def build_config(target_path, fake=False):
    home = Path.home()
    cfg = Path('/etc/robot/robotd.toml').read_text()
    extras = [
        ('kick_left', home / 'openmd-policies/candidates/leftkick/update_10000.onnx'),
        ('ground_pick', Path('/opt/robot/policies/trials/ground-pick-c3eff49a-20261027/ground_pick.onnx')),
    ]
    for slot, model in extras:
        if not model.is_file():
            raise FileNotFoundError(f'Missing policy file for {slot}: {model}')
        marker = f'{slot} = "none"'
        if marker in cfg:
            cfg = cfg.replace(marker, f'{slot} = "{model}"')
    if fake:
        cfg = cfg.replace('/dev/ttyS2', '/dev/null')
        if '/dev/tty' in cfg:
            raise RuntimeError('Unexpected /dev/tty reference in fake config')
    target_path.write_text(cfg)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fake', action='store_true', help='Run isolated robotd --fake on /dev/null')
    parser.add_argument('--duration', type=float, default=60.0, help='Max session seconds before auto-relax')
    parser.add_argument('--walk-seconds', type=float, default=0.0, help='Optional auto-zero seconds (0 = keep walking until voice stop/other action)')
    parser.add_argument('--walk-vx', type=float, default=0.30, help='Forward speed (m/s) for voice walk command')
    args = parser.parse_args()

    folder = Path.home() / 'openmd-calibration'
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    mode_tag = 'fake' if args.fake else 'real'
    receipt = folder / f'{stamp}-voice-actions-{mode_tag}.json'
    record = dict(mode=mode_tag, events=[], responses=[], frames=[], completed=False)

    connection = None
    service = None
    phase = 'startup'
    latest = None
    request_id = 0
    pending = b''
    last_voice = time.monotonic()
    last_ping = 0.0
    walk_until = 0.0
    next_walk_lease = 0.0
    cooldown_until = 0.0
    sock_path = None
    tmp_dir = tempfile.TemporaryDirectory(prefix='openmd-actions-')

    try:
        cfg_path = Path(tmp_dir.name) / 'actions.toml'
        build_config(cfg_path, fake=args.fake)
        sock_path = str(Path(tmp_dir.name) / 'fake.sock') if args.fake else REAL_SOCKET

        def send(method, params=None):
            nonlocal request_id
            request_id += 1
            msg = dict(jsonrpc='2.0', id=request_id, method=method)
            if params is not None:
                msg['params'] = params
            connection.sendall((json.dumps(msg) + '\n').encode())
            return request_id

        def check_input():
            nonlocal last_voice, last_ping
            now = time.monotonic()
            if not args.fake and service is not None and service.stdin is not None and now - last_ping > 0.5:
                os.write(service.stdin.fileno(), b'.')
                last_ping = now
            codes = []
            while select.select([sys.stdin], [], [], 0)[0]:
                data = os.read(sys.stdin.fileno(), 4096)
                if not data:
                    raise RuntimeError('voice disconnected')
                last_voice = now
                if b'Q' in data:
                    raise InterruptedError('requested quit')
                for ch in data:
                    b = bytes([ch])
                    if b in CODE_NAMES:
                        codes.append(b)
            if now - last_voice > 3.0:
                raise RuntimeError('voice heartbeat lost')
            return codes

        fall_triggered = False

        def receive(seconds):
            nonlocal pending, latest, fall_triggered
            codes = []
            if phase != 'cleanup':
                codes = check_input()
            if not select.select([connection], [], [], seconds)[0]:
                return codes
            data = connection.recv(65536)
            if not data:
                raise RuntimeError('robotd disconnected')
            pending += data
            while b'\n' in pending:
                line, pending = pending.split(b'\n', 1)
                row = json.loads(line)
                if row.get('method') == 'robot.state':
                    latest = row['params']
                    record['frames'].append(dict(phase=phase, state=latest))
                    if len(record['frames']) > 400:
                        del record['frames'][:100]
                    if phase == 'active' and not args.fake:
                        if not all(math.isfinite(x) for x in latest.get('joints', [])):
                            raise RuntimeError('nonfinite joint feedback')
                elif 'error' in row:
                    raise RuntimeError(str(row['error']))
                else:
                    record['responses'].append(row)
                    del record['responses'][:-32]
            return codes

        def call(method, params=None):
            identity = send(method, params)
            deadline = time.monotonic() + 2.5
            while time.monotonic() < deadline:
                receive(0.05)
                for resp in record['responses']:
                    if resp.get('id') == identity:
                        res = resp['result']
                        if isinstance(res, dict) and res.get('accepted') is False:
                            raise RuntimeError(str(res))
                        return res
            raise RuntimeError(f'No reply to {method}')

        last_low_bat_warn = 0.0

        def check_health(h):
            nonlocal last_low_bat_warn
            if not args.fake:
                if not h.get('healthy', False):
                    raise RuntimeError(f"health guard unhealthy: {h}")
                imu = h.get('imu') or {}
                if not imu.get('ready', False):
                    raise RuntimeError(f"health guard imu not ready: {imu}")
                bat = h.get('battery')
                if bat is not None:
                    volts = bat.get('volts', 99)
                    if volts < 6.5:
                        raise RuntimeError(f"health guard critical low battery (<6.5V): {bat}")
                    if volts < 6.9 and time.monotonic() - last_low_bat_warn > 15.0:
                        print(f"LOW_BATTERY_WARN volts={volts:.2f}V ({bat.get('percent', 0):.0f}%) 请尽快充电", flush=True)
                        last_low_bat_warn = time.monotonic()
                motors = h.get('motors')
                if motors is not None and motors.get('max_c', 0) >= 55:
                    raise RuntimeError(f"health guard high temp: {motors}")

        def run_skill(skill):
            proc = subprocess.run(
                ['robotctl', '--robot-socket', sock_path, 'robot', 'do', skill],
                capture_output=True, text=True, timeout=4,
            )
            out = (proc.stdout + proc.stderr).strip()
            print(f'SKILL {skill} rc={proc.returncode} {out}', flush=True)
            record['events'].append(dict(t=time.time(), action=skill, rc=proc.returncode, out=out[:200]))

        initialized = False
        enabled = False

        def relax_now(reason='voice'):
            nonlocal walk_until, initialized, enabled, fall_triggered
            walk_until = 0.0
            fall_triggered = False
            for m in ('robot.stop', 'robot.relax'):
                try:
                    call(m)
                except BaseException as exc:
                    print(f'RELAX {m} err={exc}', flush=True)
            initialized = False
            enabled = False
            print(f'RELAXED ({reason}, torque off, still waiting for voice)', flush=True)
            record['events'].append(dict(t=time.time(), action='relax', reason=reason))

        def ensure_enabled():
            nonlocal initialized, enabled
            if not initialized:
                print('INIT (on voice command)', call('robot.init'), flush=True)
                t_init = time.monotonic() + 2.4
                while time.monotonic() < t_init:
                    for c in receive(0.05):
                        if c == b'R':
                            relax_now('voice_during_init')
                            return False
                initialized = True
            if not enabled:
                print('ENABLE (on voice command)', call('robot.enable', dict(on=True)), flush=True)
                t_en = time.monotonic() + 0.4
                while time.monotonic() < t_en:
                    for c in receive(0.05):
                        if c == b'R':
                            relax_now('voice_during_enable')
                            return False
                enabled = True
            return True

        def dispatch(code):
            nonlocal walk_until, next_walk_lease, cooldown_until, initialized, enabled
            now = time.monotonic()
            name = CODE_NAMES[code]
            if code == b'R':
                relax_now('voice')
                cooldown_until = now + 0.3
                return
            if now < cooldown_until and code != b'S':
                print(f'COOLDOWN skip {name}', flush=True)
                return
            if code in (b'S', b'H'):
                # Static held stand (HOME) so it stands still without stepping in place.
                walk_until = 0.0
                if enabled:
                    try:
                        call('robot.enable', dict(on=False))
                    except BaseException:
                        pass
                    enabled = False
                res = call('robot.init')
                initialized = True
                print(f'ACTION stand_static(held) {res}', flush=True)
                record['events'].append(dict(t=time.time(), action='stand_static', res=res))
                cooldown_until = now + 1.0
            elif code == b'U':
                # Dynamic stand / stand-up recovery policy (velstand + limp_fall)
                walk_until = 0.0
                if not ensure_enabled():
                    return
                res = call('robot.move', dict(vx=0.0, vy=0.0, vyaw=0.0))
                print(f'ACTION standup_policy {res}', flush=True)
                record['events'].append(dict(t=time.time(), action='standup_policy', res=res))
                cooldown_until = now + 1.0
            elif code == b'W':
                if not ensure_enabled():
                    return
                res = call('robot.move', dict(vx=args.walk_vx, vy=0.0, vyaw=0.0))
                t_walk = time.monotonic()
                walk_until = (t_walk + args.walk_seconds) if args.walk_seconds > 0 else math.inf
                next_walk_lease = t_walk + 0.2
                dur_str = f'{args.walk_seconds}s' if args.walk_seconds > 0 else 'until_stop'
                print(f'ACTION walk vx={args.walk_vx} ({dur_str}) {res}', flush=True)
                record['events'].append(dict(t=time.time(), action='walk', vx=args.walk_vx, res=res))
                cooldown_until = t_walk + 0.8
            elif code in SKILL_CODES:
                walk_until = 0.0
                if not ensure_enabled():
                    return
                call('robot.move', dict(vx=0.0, vy=0.0, vyaw=0.0))
                run_skill(SKILL_CODES[code])
                cooldown_until = now + 1.2

        def start_robotd():
            if args.fake:
                log_path = Path(tmp_dir.name) / 'robotd.log'
                log_fh = log_path.open('w')
                cmd = [ROBOTD, '--fake', '--port', '/dev/null', '--params', str(cfg_path), '--socket', sock_path]
                print('START_FAKE', ' '.join(cmd), flush=True)
                return subprocess.Popen(cmd, stdout=log_fh, stderr=log_fh)
            cmd = [
                'sudo', '-n', 'systemd-run', '--quiet', f'--unit={UNIT}',
                '--pipe', '--wait', '--property=TimeoutStopSec=3s', '--property=Group=radxa',
                '--property=RuntimeDirectory=openmd-official-test',
                '--setenv=RUST_LOG=info', '/usr/bin/python3', '-I', '-c',
                (folder / 'hold_watch.py').read_text(), ROBOTD,
                '--params', str(cfg_path), '--socket', sock_path,
            ]
            print('START_REAL', UNIT, flush=True)
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL)
            os.write(proc.stdin.fileno(), b'.')
            return proc

        lock_ctx = Path(f'/run/user/{os.getuid()}/openmd-bus.lock').open('a') if not args.fake else None
        try:
            if lock_ctx is not None:
                fcntl.flock(lock_ctx, fcntl.LOCK_EX | fcntl.LOCK_NB)
                if subprocess.run(['pgrep', '-x', 'robotd'], capture_output=True).returncode == 0:
                    raise RuntimeError('Another robotd is running')
            service = start_robotd()
            deadline = time.monotonic() + 8.0
            while not Path(sock_path).exists() and time.monotonic() < deadline:
                if service.poll() is not None:
                    raise RuntimeError('robotd exited early')
                time.sleep(0.05)
            connection = socket.socket(socket.AF_UNIX)
            connection.settimeout(1.0)
            connection.connect(sock_path)
            call('robot.subscribe', dict(hz=25))

            # Wait for telemetry (battery / motors / imu.ready) to populate
            t_wait = time.monotonic() + 6.0
            health = None
            while time.monotonic() < t_wait:
                receive(0.1)
                health = call('robot.health')
                if args.fake:
                    break
                if health.get('healthy') and (health.get('imu') or {}).get('ready') and 'battery' in health and 'motors' in health:
                    break
                time.sleep(0.2)
            check_health(health)
            record['initial_health'] = health
            print('INITIAL_HEALTH', json.dumps(health), flush=True)

            # Stay relaxed until the first voice action command arrives.
            phase = 'active'
            session_end = time.monotonic() + args.duration
            next_health = time.monotonic() + 1.0
            print('READY_ACTIONS (torque off, waiting for voice): stand|walk|sit|kick-left|kick-right|ground-pick|roulade|home|release', flush=True)
            while time.monotonic() < session_end:
                codes = receive(0.05)
                if fall_triggered:
                    relax_now('fall_detected')
                    continue
                if b'R' in codes:
                    dispatch(b'R')
                    continue
                for code in codes:
                    dispatch(code)
                now = time.monotonic()
                if walk_until:
                    if now >= walk_until:
                        walk_until = 0.0
                        res = call('robot.move', dict(vx=0.0, vy=0.0, vyaw=0.0))
                        print('ACTION walk_auto_zero', res, flush=True)
                        record['events'].append(dict(t=time.time(), action='walk_auto_zero', res=res))
                    elif now >= next_walk_lease:
                        call('robot.move', dict(vx=args.walk_vx, vy=0.0, vyaw=0.0))
                        next_walk_lease = now + 0.2
                if now >= next_health:
                    check_health(call('robot.health'))
                    next_health = now + 1.0
            record['completed'] = True
        except InterruptedError as exc:
            if str(exc) in ('requested release', 'requested quit'):
                record['completed'] = True
                print('SESSION_QUIT', flush=True)
            else:
                record['error'] = str(exc)
        except BaseException as exc:
            record['error'] = str(exc)
            print('SESSION_ENDED', str(exc), flush=True)
        finally:
            phase = 'cleanup'
            if connection is not None:
                for method in ('robot.stop', 'robot.relax'):
                    try:
                        print('CLEANUP', method, call(method), flush=True)
                    except BaseException as exc:
                        record.setdefault('cleanup_errors', []).append(str(exc))
                connection.close()
            if service is not None:
                if args.fake:
                    service.terminate()
                elif service.stdin is not None:
                    service.stdin.close()
                try:
                    service.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    record['watchdog_timeout'] = True
                    service.kill()
            if lock_ctx is not None:
                lock_ctx.close()
            receipt.write_text(json.dumps(record, indent=2))
            print('RECEIPT', receipt, 'COMPLETED', record['completed'], flush=True)
    finally:
        tmp_dir.cleanup()

    if not record['completed'] or record.get('watchdog_timeout') or record.get('cleanup_errors'):
        raise SystemExit(2)


if __name__ == '__main__':
    for sig in (signal.SIGHUP, signal.SIGTERM):
        signal.signal(sig, interrupted)
    main()
