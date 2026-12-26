"""Offline Mandarin intent preview. Optional local stop requests from live audio only."""
from duck_commands import COMMANDS, CLIPS
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
import wave


def intent(text):
    text = ''.join(text.split()).strip('。！？')
    if '暂停' in text or text in ('停止', '停下', '停'):
        return '暂停'
    return text if text in CLIPS else None


def request_stop():
    from http.client import HTTPConnection
    conn = HTTPConnection("127.0.0.1", 8780, timeout=1)
    try:
        conn.request("POST", "/api/mode", b'{"mode":"stop"}',
                     {"Origin": "http://127.0.0.1:8780", "Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 202 or not json.load(response).get("accepted"):
            raise RuntimeError("stop rejected")
    finally:
        conn.close()


def recognize(stream, model, seconds, pause_only=False):
    from vosk import KaldiRecognizer
    from home_link import Link
    link = Link()
    grammar = [*COMMANDS, "放松", "暂停", "停止", "停下", "不要", "[unk]"]
    recognizer = KaldiRecognizer(model, 16000, json.dumps(grammar, ensure_ascii=False))
    recognizer.SetWords(True)
    state = '待机'
    deadline = time.monotonic() + seconds
    print('常驻监听，HOME 需单独开启受支撑会话' if pause_only else '仅预览，不控制关节。请分开说：站立、走路、暂停。', flush=True)

    def handle(result):
        nonlocal state
        text = json.loads(result).get('text', '')
        cmd = intent(text)
        if not text:
            return
        if pause_only:
            confidence = min([w['conf'] for w in json.loads(result).get('result',[])] or [0])
            if link.command(''.join(text.split()), confidence):
                print('HOME session command', text, flush=True)
                return
            if cmd == '暂停':
                try:
                    request_stop()
                    print('暂停请求已入队，尚未确认实机停止', flush=True)
                except Exception as error:
                    print('暂停请求失败', error, flush=True)
            elif cmd:
                print(cmd, '已锁定', flush=True)
            return
        if cmd == '走路' and state != '站立':
            print('预览：请先站立', flush=True)
            return
        if cmd:
            state = cmd
        print('预览：', cmd or '未匹配', '| 状态：', state, flush=True)

    while time.monotonic() < deadline:
        data = stream(1600)
        if not data:
            break
        if pause_only:
            link.send(b'.')
        if recognizer.AcceptWaveform(data):
            handle(recognizer.Result())
    handle(recognizer.FinalResult())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--wav')
    source.add_argument('--mic', action='store_true')
    parser.add_argument('--model', type=Path, default=Path('vosk-model-small-cn-0.22'))
    parser.add_argument('--pause-only', action='store_true')
    args = parser.parse_args()
    if args.pause_only and not args.mic:
        parser.error('Live microphone required')
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    from vosk import Model, SetLogLevel
    SetLogLevel(-1)
    model = Model(str(args.model))
    if args.wav:
        with wave.open(args.wav, 'rb') as f:
            if f.getparams()[:3] != (1, 2, 16000):
                parser.error('Expected mono 16 kHz PCM16')
            recognize(f.readframes, model, 60)
    else:
        with subprocess.Popen(['arecord', '-q', '-D', 'plughw:aic3104,0',
                               '-f', 'S16_LE', '-r', '16000', '-c', '1',
                               '-d', '30', '-t', 'raw'], stdout=subprocess.PIPE) as mic:
            try:
                recognize(lambda n: mic.stdout.read(n * 2), model, 35, args.pause_only)
                if mic.wait(timeout=2):
                    raise SystemExit('Microphone capture failed')
            finally:
                if mic.poll() is None:
                    mic.terminate()


if __name__ == '__main__':
    main()
