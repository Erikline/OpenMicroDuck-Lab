"""Inspect HD1910 feedback or explicitly set one aligned group to midpoint."""
import argparse
import datetime
import fcntl
import os
import json
from pathlib import Path
import subprocess
import time

import serial

GROUPS = dict(left=list(range(20, 25)), right=list(range(10, 15)),
              head=list(range(30, 34)), mouth=[34])
GROUPS["all"] = sum(GROUPS.values(), [])


def transact(port, servo_id, instruction, parameters, response_length):
    body = bytes([servo_id, len(parameters) + 2, instruction]) + bytes(parameters)
    packet = b'\xff\xff' + body + bytes([(~sum(body)) & 255])
    port.reset_input_buffer()
    port.write(packet)
    port.flush()
    received = b''
    deadline = time.monotonic() + .3
    while time.monotonic() < deadline:
        received += port.read(64)
        for start in range(len(received) - 5):
            frame = received[start:start + response_length + 4]
            if len(frame) != response_length + 4 or frame == packet:
                continue
            if frame[:4] != b'\xff\xff' + bytes([servo_id, response_length]):
                continue
            if sum(frame[2:]) & 255 != 255:
                continue
            if frame[4] != 0:
                raise RuntimeError(f'Servo {servo_id} status {frame[4]}')
            return frame[5:-1]
    raise RuntimeError(f'Servo {servo_id} did not acknowledge instruction {instruction:#x}')


def snapshot(port, servo_id):
    data = transact(port, servo_id, 2, [31, 33], 35)
    position = int.from_bytes(data[25:27], 'little')
    return dict(id=servo_id, offset_raw=int.from_bytes(data[:2], 'little'),
                position=position, torque=data[9], register_start=31,
                register_data_hex=data.hex())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=GROUPS)
    parser.add_argument("--write-zero", action="store_true")
    parser.add_argument("--ids", nargs="+", type=int)
    args = parser.parse_args()
    ids = args.ids or GROUPS[args.group]
    if len(set(ids)) != len(ids) or not set(ids) <= set(GROUPS[args.group]):
        parser.error("Use unique IDs from the selected group")
    if args.write_zero:
        if args.group in ("all", "mouth"):
            parser.error("Write only left, right or head")
        phrase = "ZERO " + " ".join(map(str, ids))
        if input(f"Permanent midpoint change. Confirm fixed pose with {phrase}: ") != phrase:
            raise SystemExit("Cancelled")

    state = subprocess.run(["systemctl", "is-active", "robotd"], capture_output=True, text=True)
    running = subprocess.run(["pgrep", "-x", "robotd"], capture_output=True)
    if state.stdout.strip() != "inactive" or running.returncode != 1:
        raise SystemExit("Check robotd and UART ownership first")
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder = Path.home() / "openmd-calibration"
    folder.mkdir(exist_ok=True)
    mode = "write" if args.write_zero else "read"
    receipt = folder / f"{stamp}-{args.group}-{mode}.json"
    record = dict(ids=ids, before=[], changes=[], after=[], complete=False)

    def save():
        temporary = receipt.with_suffix('.tmp')
        temporary.write_text(json.dumps(record, indent=2))
        temporary.replace(receipt)

    with serial.Serial('/dev/ttyS2', 1000000, timeout=.03, write_timeout=.3, exclusive=True) as port:
        record['before'] = [snapshot(port, servo_id) for servo_id in ids]
        save()
        print("BACKUP", receipt, flush=True)
        for row in record["before"]:
            pos = row["position"]
            angle = f"{180 - pos * 360 / 4096:+.2f} deg" if pos < 4096 else "INVALID"
            print(f"ID={row['id']} raw={pos} angle={angle} torque={row['torque']}")
        if any(r["torque"] or r["position"] >= 4096 for r in record["before"]):
            raise SystemExit("Check torque and position. No midpoint written.")
        if not args.write_zero:
            record["complete"] = True
            save()
            return
        try:
            for servo_id in ids:
                change = dict(id=servo_id, state='pending')
                record['changes'].append(change)
                save()
                current = snapshot(port, servo_id)
                initial = next(r for r in record["before"] if r["id"] == servo_id)
                if current["torque"] or abs(current["position"] - initial["position"]) > 16:
                    raise RuntimeError(f"Check torque or pose of {servo_id}")
                transact(port, servo_id, 0x0B, [], 2)
                time.sleep(.05)
                result = snapshot(port, servo_id)
                change.update(state='acknowledged', feedback=result)
                save()
                print('CALIBRATED', servo_id, result, flush=True)
                if result['torque'] != 0 or abs(result['position'] - 2048) > 16:
                    raise RuntimeError(f'Servo {servo_id} moved or did not reach midpoint')
            record['after'] = [snapshot(port, servo_id) for servo_id in ids]
            record['complete'] = all(row['torque'] == 0 and abs(row['position'] - 2048) <= 16
                                     for row in record['after'])
            if not record['complete']:
                raise RuntimeError('Final pose changed during calibration; inspect the receipt')
        except Exception as error:
            record['error'] = str(error)
            raise
        finally:
            save()
    print('VERIFIED', json.dumps(record['after']), flush=True)
    print('RECEIPT', receipt, flush=True)


if __name__ == '__main__':
    with Path(f'/run/user/{os.getuid()}/openmd-bus.lock').open('a') as bus_lock:
        fcntl.flock(bus_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        main()
