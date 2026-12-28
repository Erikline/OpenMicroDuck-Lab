# 用一段录音预览中文口令

[首页](../README.md) · [链路图](architecture.md)

## 先在本地验证文本

在仓库根目录使用 macOS 或 Linux，以下命令只导入文本匹配函数。

~~~sh
PYTHONPATH=scripts python3 -c "from voice_preview import intent; print([intent(t) for t in ('站立', '左脚 踢球', '停止', '天气')])"
~~~

预期输出为 `['站立', '左脚踢球', '暂停', None]`。这一步不加载模型、不接触机器人。

## 部署离线识别预览

准备解压后的中文 Vosk 模型目录和自己的录音。依次说“站立”“走路”“暂停”，每句之间留出静音。下面假设文件都在仓库外，系统已安装 FFmpeg。

~~~sh
python3 -m venv ../duck-preview-env
../duck-preview-env/bin/python -m pip install vosk
ffmpeg -i ../commands.m4a -ac 1 -ar 16000 -c:a pcm_s16le ../commands.wav
../duck-preview-env/bin/python scripts/voice_preview.py --wav ../commands.wav --model ../vosk-model-small-cn-0.22
~~~

[预览程序](../scripts/voice_preview.py)要求单声道、16 kHz、16 位 PCM。直接说“走路”时预览会提示先站立。这里不传麦克风或常驻控制参数。识别结果随录音、停顿和模型而变。

## 可选聊天尚缺什么

| 位置 | 现有文件 | 接入前检查 |
| --- | --- | --- |
| Radxa | [音频发送器](../scripts/agnes_wake.py) | 采集循环尚未调用 start() 返回的 feed。需由操作者明确开启音频转发 |
| Radxa | [SSH 中继](../scripts/agnes_relay.py) | Mac 端查找 ~/openmd-voice/agnes_pcm.py，部署时需将此文件按该名称放置。确认用户运行目录、flock、aplay 与声卡名称 |
| Mac | [聊天桥](../scripts/agnes_chat.py) | 依赖 requests、vosk、say、ffmpeg、SSH。模型目录与 key 文件放在 ~/.config/openmd-agnes/，仅用户本人可读 |

开启中继会向 Mac 传送音频。Mac 识别到“小鸭子”开头的话后，会把问题和最近最多六条历史消息发给外部服务。先取得在场人员同意。不要把录音、密钥或主机信息上传到仓库。离线预览无需聊天密钥。

**验证边界**　文本测试不验证麦克风、外部服务或实机关节响应。不要把识别日志当作机器人已经停止的证据。
