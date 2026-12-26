"""Mac bridge. Only wake-prefixed transcripts go to Agnes."""
import base64, subprocess, sys, tempfile, time
from pathlib import Path
import requests

ROOT = Path.home()/'.config/openmd-agnes'
MODEL = 'agnes-3.0-flash'
SYSTEM = '你是桌面机器人小鸭子。偶尔用一声嘎打招呼。用简短亲切的中文口语回答，限四十字，不用表情和格式。你只能聊天，无法控制或感知关节，不能声称执行了动作。不要复述唤醒词。'


def answer(question, history):
    messages = [dict(role='system',content=SYSTEM), *history[-6:], dict(role='user',content=question)]
    r = requests.post('https://apihub.agnes-ai.com/v1/chat/completions',
                      headers={'Authorization':'Bearer '+(ROOT/'key').read_text().strip()},
                      json=dict(model=MODEL,messages=messages,max_tokens=180,stream=False),
                      timeout=(4,12),allow_redirects=False)
    r.raise_for_status()
    reply = r.json()['choices'][0]['message']['content'].strip()[:96]
    if not reply:
        raise ValueError('empty')
    history[:] = messages[1:] + [dict(role='assistant',content=reply)]
    return reply


def speak(text):
    with tempfile.TemporaryDirectory() as tmp:
        a,w = Path(tmp)/'a.aiff',Path(tmp)/'a.wav'
        subprocess.run(['say','-v','Tingting','-r','200','-o',a],input=text.encode(),check=True,timeout=10)
        # Raise pitch by about four semitones, then restore conversational speed.
        filters = ('aresample=16000,asetrate=20000,aresample=16000,atempo=0.84,'
                   'highpass=f=150,equalizer=f=1350:t=q:w=1.3:g=2,alimiter=limit=0.8:level=0')
        subprocess.run(['ffmpeg','-loglevel','error','-i',a,'-af',filters,
                        '-ac','1','-ar','16000','-c:a','pcm_s16le',w],check=True,timeout=8)
        return base64.b64encode(w.read_bytes())+b'\n'


def question(rec, pcm):
    import json
    if rec.AcceptWaveform(pcm):
        text = ''.join(json.loads(rec.Result()).get('text','').split())
        if text.startswith('小鸭子'):
            return text[3:163] or '你好'


def bridge(host, model):
    from vosk import KaldiRecognizer
    rec = KaldiRecognizer(model,16000)
    history, last = [], 0
    with subprocess.Popen(['ssh','-S',str(ROOT/'socket'),'-o','BatchMode=yes','-o','ServerAliveInterval=10',
                           '-o','ConnectTimeout=5',host,'cd openmd-voice && python3 -u agnes_pcm.py'],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        waiting = False
        for count,line in enumerate(proc.stdout):
            if line.strip()==b'RESET':
                rec.Reset()
                waiting = False
                continue
            if waiting:
                continue
            if count==0:
                print('PCM ready',flush=True)
            prompt = question(rec,base64.b64decode(line))
            if not prompt:
                continue
            waiting = True
            if time.monotonic()-last > 120:
                history.clear()
            last = time.monotonic()
            try:
                reply = answer(prompt,history)
                print('chat ok',flush=True)
            except Exception as error:
                print(type(error).__name__,flush=True)
                reply = '网络有点忙，稍后再问我吧。'
            try:
                audio = speak(reply)
            except (OSError, subprocess.SubprocessError):
                print('synthesis failed',flush=True)
                audio = b'\n'
            proc.stdin.write(audio)
            proc.stdin.flush()


if __name__ == '__main__':
    from vosk import Model, SetLogLevel
    SetLogLevel(-1)
    model = Model(str(ROOT/'vosk-model-small-cn-0.22'))
    while True:
        try:
            bridge(sys.argv[1],model)
        except (OSError, ValueError) as error:
            print(type(error).__name__,flush=True)
        time.sleep(5)
