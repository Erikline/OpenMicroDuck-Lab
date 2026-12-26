from duck_commands import CLIPS
import os, subprocess as sp, time, json
from pathlib import Path
def choose(msg):
    if msg.endswith(' 已锁定'):
        return CLIPS.get(msg.removesuffix(' 已锁定'))
    if msg.startswith('暂停请求已入队'): return 'ack'
    if msg.startswith('暂停请求失败'): return 'fail'

def run():
    lock=f'/run/user/{os.getuid()}/openmd-battery-audio.lock'
    until=0
    with sp.Popen(['journalctl','--user','-u','openmd-voice.service','-n','0','-f','-o','json'],stdout=sp.PIPE,text=True) as events:
        for line in events.stdout:
            e=json.loads(line)
            clip=choose(e.get('MESSAGE',''))
            if not clip or int(e['__MONOTONIC_TIMESTAMP'])/1e6 < until: continue
            if clip == 'stand':
                if time.monotonic()-int(e['__MONOTONIC_TIMESTAMP'])/1e6 > 2: continue
                from stand_router import preview
                clip=preview()
            try:
                rc=sp.run(['flock','-n',lock,'aplay','-N','-q','-D','plughw:aic3104,0',f'replies/{clip}.wav'],timeout=6).returncode
                print(clip,rc,flush=True)
            except sp.TimeoutExpired:
                print('audio timeout',flush=True)
            until=time.monotonic()+1.5
if __name__=='__main__': run()
