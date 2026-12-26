"""Build the local voice prompts with the same timbre as AI chat."""
from pathlib import Path
import base64, sys, wave
from agnes_chat import speak

PROMPTS = {
    'sit': '收到坐姿口令，电机还锁着。',
    'left': '收到左腿射门口令，电机还锁着。',
    'right': '收到右腿射门口令，电机还锁着。',
    'pick': '收到捡东西口令，电机还锁着。',
    'roll': '收到向前翻的口令，电机还锁着。',
    'recover': '收到跌倒自救口令，电机还锁着。',

    'fold': '嘎，双腿弯着呢。选好了起身模型，电机还锁着。',
    'straight': '身体挺直啦，选好了基础站姿，电机还锁着。',
    'horizontal': '我躺着呢，选好了起身模型，电机还锁着。',
    'uneven': '两边膝盖弯得不一样，我先不动哦。',
    'unclear': '姿势还没看清，我先不动哦。',
    'stand': '收到啦，电机还锁着。',
    'walk': '嘎，行走还没开放，我先不动哦。',
    'ack': '停止请求已发出，请确认我停稳了。',
    'fail': '停止请求失败，请立即检查电源。',
}

if __name__ == '__main__':
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=True)
    for name,text in PROMPTS.items():
        target = folder/(name+'.wav')
        target.write_bytes(base64.b64decode(speak(text)))
        with wave.open(str(target)) as wav:
            assert wav.getparams()[:3] == (1,2,16000)
            assert 0.3 < wav.getnframes()/16000 < 5.8, name
    print(len(PROMPTS),'validated')
