# 从策略到关节，数据经过哪里？

[首页](../README.md) · [仿真对照](../README.md#仿真录像)

```mermaid
flowchart TB
  subgraph GPU["Linux GPU 服务器"]
    T["MJLab + PPO"] --> P["导出 ONNX"]
    P --> A["策略推理"]
    A -->|动作| M["MuJoCo"]
    M -->|观测| A
    M --> V["仿真看板与回放"]
  end
  subgraph BOARD["Radxa ZERO 3W"]
    W["WAV 文件"] --> D["离线预览"] --> OUT["终端文字"]
    MIC["麦克风"] --> R["本地识别"]
    R -->|已开启受支撑会话| L["本地 Unix socket"]
    L --> G["动作守护逻辑"] --> B["robotd"]
    B --> U["UART2 / Zero Robot HAT"]
    Q["独占串口的 PING 工具"] --> U
    U --> S["15 个舵机与 IMU 桥"]
  end
```

## 三个需要单独验证的环节

1. **策略导出**　[训练队列](../scripts/train_flat_skills.py)生成的策略由[回放程序](../scripts/render_flat_skill.py)加载。图中的仿真闭环没有自动部署到主板的步骤。
2. **串口归属**　图中两条通往 UART2 的路径互斥。先按[串口检查](../README.md#zero)核对占用情况。总线的 PING 应答只能证明通信成功。
3. **语音路由**　[文件预览](../scripts/voice_preview.py)只显示识别结果。[会话桥](../scripts/home_link.py)通过本地连接传递动作码。[动作处理](../scripts/voice_actions_guarded.py)依赖板端环境。聊天回复没有通向关节的接口。

## 可选聊天链路

板端 PCM 数据源 → 本地数据报套接字 → SSH 中继 → Mac 上的 Vosk → 唤醒词过滤 → 外部聊天服务 → Mac 合成 WAV → 主板播放。当前仓库只提供这些组件，采集端还需接线。原始音频会经过 SSH 到达 Mac，唤醒词过滤发生在 Mac 上。
