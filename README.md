# OpenMicroDuck 学习指南 · 让一只虚拟小鸭子学走路

**实验环境** · Linux x86_64，单张 NVIDIA A100 40 GB，Python 3.12.3，PyTorch 2.9.1+cu128，MuJoCo 3.10.0。小鸭子在带关节齿隙的平地模型上以 50 Hz 学习行走。[环境配置、安装命令与 GPU 验证](docs/environment.md)

**服务器工作目录**：登录 A100 后执行 `cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl`。GPU 训练直接调用该目录下的 `.venv/bin/train`，结果保存在 `logs/rsl_rl/openmd_velocity/`。[可复制的训练命令](docs/learning-guide.md#第三课复现训练并验收权重)

给同一只虚拟小鸭子换三个“大脑”，从相同姿势出发，都让它以 **0.20 米/秒**往前走。左边的鸭子练过 5 轮，很快向前栽倒；中间的练过 300 轮，已经能迈步；右边用的是 JoyandAI 发布的行走策略。**先看脚，再看它最终朝哪个方向走。** [观看三种权重的并排视频](runs/2026-11-28-a100-300/compare.mp4)

[![同一出发姿态下，左边 5 轮小鸭子触发跌倒后停帧，中间 300 轮和右边官方策略继续迈步](runs/2026-11-28-a100-300/compare-preview.gif)](runs/2026-11-28-a100-300/compare.mp4)

上图截取自实际 MuJoCo 闭环回放，按原速循环前 4 秒。每只小鸭子每隔 0.02 秒用自己的 ONNX 权重决定下一步动作。完整 MP4 含半速回放，也可单独看[5 轮权重的三次跌倒录像](runs/2026-11-28-a100-smoke/replay/openmd-smoke.mp4)。

## 从上方看，小鸭子偏到哪里了？

![三次 4 秒闭环回放的机身俯视轨迹；蓝线为 300 轮，绿线为官方，橙线为 5 轮](runs/2026-11-28-a100-300/walking-paths.png)

横轴向右是出发时的正前方，虚线是直行参考线；曲线向下表示偏到小鸭子的右侧。看第三次回放的蓝线：300 轮策略在第 1、2、4 秒分别右偏约 **5、12、25 厘米**，全程保持站立。小箭头给出每整秒的机身朝向，帮助区分“身体朝哪边”和“机身实际移向哪边”。[查看 32 个环境的终点分布与轨迹读法](runs/2026-11-28-a100-300/README.md#从俯视图读懂偏航和侧移)

**走偏了怎么扣分？** 这次配方按机身的瞬时平移、转动速度给跟踪分。起始直线的横向距离用于评估，未单独加入训练奖励。[小鸭子的评分表：实际权重与单步算例](docs/walking-rewards.md)

## 300 轮 PPO 学到了什么？

![300 轮 TensorBoard 实测曲线，依次为策略损失、价值损失、平均回报和平均回合长度](runs/2026-11-28-a100-300/training-curves.png)

浅线是每轮记录，深线是最近 20 轮的平均值。右上图的价值损失上升，同时下排的平均回报和回合长度也在增长。最直接的检验是把权重放回仿真：在相同的 0.20 米/秒直行指令下，300 轮权重的 **32/32** 个环境都撑满 10 秒，但沿起始方向的速度中位数只有 **0.034 米/秒**；官方权重同样 **32/32** 撑满，速度为 **0.115 米/秒**。这只鸭子学会了保持平衡，直行能力还有差距。[怎样结合 loss 和步态判断训练稳定性](runs/2026-11-28-a100-300/README.md#怎样读这次的-ppo-loss)

## 从哪里开始学

这是基于 JoyandAI OpenMicroDuck 的中文实验学习指南。只用 GitHub 就能学完下面四课、下载视频和检查实验数据。亲自训练时才需要 NVIDIA GPU 服务器。

| 学习顺序 | 动手做什么 | 学完能回答什么 |
|---|---|---|
| 1 · [看小鸭子摔倒](docs/learning-guide.md#第一课看一次跌倒) | 看第一个试验的原速和慢动作，再找到终止时间 | 录像为什么停在这一帧？ |
| 2 · [理解 PPO](docs/learning-guide.md#第二课跟着一轮-ppo-训练走) | 跟着一次采样、评分、更新，算出这批经验有多少步 | 人写了哪些规则，小鸭子自己学了什么？ |
| 3 · [复现一次训练](docs/learning-guide.md#第三课复现训练并验收权重) | 对照 5 轮冒烟测试和 300 轮实验，找到命令、日志、PT 和 ONNX | 如何确认程序跑完、权重可用？ |
| 4 · [判断走得好不好](docs/learning-guide.md#第四课用同一把尺比较步态) | 在相同条件下比较自训练和官方权重 | 一只鸭子走满 10 秒，为什么仍可能走不直？ |

想看走路以外的动作，可直接翻到[七类动作与官方权重](docs/learning-guide.md#还能学哪些动作)。在实验室网络内，可通过[交互式回放服务说明](services/policy-gallery/README.md)切换权重、旋转视角、暂停和逐帧观察。校外查看上面的 MP4 即可。

## 仓库里有什么

| 想找的材料 | 入口 |
|---|---|
| 实际运行的命令、包版本和数值检查 | [A100 上的 5 轮实验](runs/2026-11-28-a100-smoke/README.md) |
| 32 个环境的对照结果、训练配置与模型 | [300 轮训练与官方行走权重对照](runs/2026-11-28-a100-300/README.md) |
| 如何从 ONNX 得到一段闭环仿真录像 | [回放脚本与录制记录](runs/2026-11-28-a100-smoke/replay/README.md) |
| 项目最初如何从开机走到硬件通信成功 | [Debian 与 SSH](docs/01-radxa-debian-ssh.md) → [HAT 与供电](docs/02-hat-uart-power.md) → [舵机响应记录](docs/03-servo-id-scan.md) → [运行时诊断](docs/04-runtime-diagnostics.md) |
| 实验准备与排障 | [GPU 资源预检实例](runs/2026-11-28-openmd-smoke-preflight.md) · [实验准备手册](docs/05-offline-rl-training.md) · [排障记录](docs/06-troubleshooting.md) |

**硬件进度。** Radxa 已启动 Debian；接入匹配的 7.4 V 电池后，相同的只读 PING 扫描得到 15 个预期舵机 ID 和桥接模块地址 200 的响应。IMU 数据质量、关节控制和真实运动仍待验证，板端运行时服务也尚待修复。外壳损坏期间，本指南的训练、评估和回放全部在仿真中进行。

机器人设计与预训练权重来自 [JoyandAI/OpenMicroDuck](https://github.com/JoyandAI/OpenMicroDuck/tree/b68c608e65d55a064b5d9e27f97d84e905862bdc)。训练使用 [JoyandAI/microduck_rl 的固定提交](https://github.com/JoyandAI/microduck_rl/tree/c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77)。本仓库记录本实验室的复现过程、测量结果和回放工具。
