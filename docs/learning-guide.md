# OpenMicroDuck 离线强化学习入门

这四课沿用同一个问题：给小鸭子一个前进指令，它能否保持平衡，并走向指定方向？前三个观察练习都能用仓库里已经保存的材料完成。

## 第一课：看一次跌倒

打开 [5 轮权重的三次回放](../runs/2026-11-28-a100-smoke/replay/openmd-smoke.mp4)。每次先播原速，再播四分之一速。看第一次的最后半秒：头和躯干向前倾，脚下的支撑没有及时跟上。时间停在 1.06 秒时，仿真已经触发 `fell_over`。该任务以机身倾角超过 70° 作为跌倒判据，视频保留终止姿态。

**自己查一次。** 打开[三次试验的原始记录](../runs/2026-11-28-a100-smoke/replay/results.json)，找第一条的 `seconds`、`forward_m` 和 `end`。机身沿初始朝向移动约 14 厘米，其中包含向前倾倒的位移。为什么只记录“往前移动了多远”容易高估这套策略？带着这个问题看第四课。

## 第二课：跟着一轮 PPO 训练走

假设指令是“向前走”。人定义小鸭子的身体、它能感觉到什么、怎样计分；具体怎样配合左右腿，由策略在仿真中试出来。

1. **看。** 每隔 0.02 秒仿真时间，策略网络（actor）读取 61 个数，包括姿态相关信息、关节状态、上一步动作和当前指令。
2. **动。** 策略给出 14 个关节动作。MuJoCo Warp 根据质量、接触、摩擦和 HD-1910 的执行器模型推进虚拟身体，得到下一步状态。
3. **评分。** 任务会检查速度跟踪、身体是否直立、动作变化是否过猛等。另一个网络（critic）估计从当前姿势出发通常能积累多少回报。例如，一步迈得很远，紧接着却摔倒，后面几步的结果也会影响对此动作的评价。
4. **学。** PPO 根据动作表现比预期好多少来更新策略，使表现较好的动作在类似状态下更可能出现。它用裁剪目标约束更新幅度。多个虚拟环境共享同一个策略，采完一批再一起更新。

**算一算。** 第一次实验有 64 个环境，每个环境每轮走 24 步，每轮共 1,536 步；5 轮共 7,680 步。扩大到 1,024 个环境后，300 轮共 7,372,800 步。在[配置](../runs/2026-11-28-a100-300/params/agent.yaml)中找到 `num_steps_per_env`，再到[日志](../runs/2026-11-28-a100-300/train.log)末尾核对 `Total steps`。

**代码从哪里来？** JoyandAI 的训练工程选择小鸭子模型、任务和奖励，MJLab 组织仿真，RSL-RL 执行 PPO 更新。实验室编写启动、归档和回放工具。想读论文可以先看第 3 节的图 1 理解裁剪，再用第 5 节 Algorithm 1 对照上面四步。[上游训练配置](https://github.com/JoyandAI/microduck_rl/blob/c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77/src/mjlab_microduck/tasks/openmd_env_cfg.py) · [PPO 原论文](https://arxiv.org/pdf/1707.06347)

## 第三课：复现训练并验收权重

运行地点是独立的 NVIDIA Linux 服务器。先用 `nvidia-smi`、`uname -m` 和 `df -h` 核对计算进程、架构和可用空间。在可写实验目录取得训练源码并固定到本实验版本：

```bash
git clone --single-branch --branch openmd-training https://github.com/JoyandAI/microduck_rl.git
cd microduck_rl
git checkout --detach c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77
```

在这个目录按[实际安装记录](../runs/2026-11-28-a100-smoke/README.md)建立 Python 3.12 环境、安装锁定的依赖并运行预检。看到 `HD-1910 m6 OK`，再核对行走任务映射到 `get_openmd_walk_backlash_spec`。下面是 5 轮实验的核心训练调用；完整脚本还记录 GPU 占用、起止时间和退出码。[实际启动脚本](../runs/2026-11-28-a100-smoke/train.sh)

```bash
CUDA_VISIBLE_DEVICES=0 OMP_NUM_THREADS=4 PYTHONUNBUFFERED=1 \
  .venv/bin/train Mjlab-Velocity-Flat-Backlash-OpenMD \
  --env.scene.num-envs 64 --agent.max-iterations 5 \
  --agent.seed 42 --agent.logger tensorboard --agent.run-name smoke_a100_64x5_s42
```

上例使用本次实验分配到的 GPU 0。复现时将编号换成获分配的卡。任务名中的 `Flat` 表示平地，`Backlash` 表示模拟传动齿隙，`OpenMD` 选择这只 HD-1910 小鸭子。

| 验收问题 | 实际可以检查什么 |
|---|---|
| 五轮是否跑完？ | 看日志中的迭代 0 至 4、累计步数 7,680，以及[退出码](../runs/2026-11-28-a100-smoke/exit.txt)。 |
| 更新过程有没有数值异常？ | [全量标量](../runs/2026-11-28-a100-smoke/scalars.json)中五轮的 `Episode_Termination/nan_state` 均为 0；[校验记录](../runs/2026-11-28-a100-smoke/validation.txt)还检查了 checkpoint 张量。 |
| 哪个文件用来继续训练？ | [model_4.pt](../runs/2026-11-28-a100-smoke/model_4.pt) 保存 actor、critic 和优化器等状态。编号从 0 开始，所以 4 对应第 5 轮。 |
| 哪个文件给模拟器选择动作？ | [policy.onnx](../runs/2026-11-28-a100-smoke/policy.onnx) 用于推理，带观测归一化；[接口检查](../runs/2026-11-28-a100-smoke/onnx-check.txt)验证了单个环境的输入形状为 1 × 61、输出为 1 × 14。 |

完成以上验收后，下一步是让策略在仿真里实际控制小鸭子。每一步都把动作执行后的**新状态**送回同一策略，这叫闭环回放。[闭环回放实现](../runs/2026-11-28-a100-smoke/replay/simulate.py) · [扩大至 300 轮的实际命令](../runs/2026-11-28-a100-300/train.sh)

## 第四课：用同一把尺比较步态

打开[并排录像](../runs/2026-11-28-a100-300/compare.mp4)。再看下面的另一组实验：三套权重都接收相同的 0.20 米/秒前进指令，横移和转向指令为零，32 个环境各观察最多 10 秒。前向速度沿出发时的朝向计算。

| 权重 | 满 10 秒的环境 | 前向速度中位数 | 有效速度样本数 |
|---|---:|---:|---:|
| 自训练 5 轮 | 17/32 | 0.00063 米/秒 | 19 |
| 自训练 300 轮 | 32/32 | 0.03380 米/秒 | 32 |
| JoyandAI 行走 m9999 | 32/32 | 0.11514 米/秒 | 32 |

**读表练习。** 300 轮与官方策略都撑满了 10 秒，为什么向前速度差这么多？查看[300 轮的逐环境结果](../runs/2026-11-28-a100-300/eval-300.json)中的 `heading_change_deg`。300 轮组的末端绝对航向变化中位数约 101°，官方组约 32°。一只鸭子可以稳稳地迈步，却逐渐转向侧面。存活数、沿初始方向的位移和航向要放在一起读。

5 轮组只有 19 条轨迹持续了至少 5 秒，满足上游脚本的速度统计条件；存活统计仍包含全部 32 条。视频展示一条轨迹，批量测试反映这组初始条件下的分布。以上结果只覆盖固定指令的仿真直行。[完整评估设置与数据](../runs/2026-11-28-a100-300/README.md)

## 还能学哪些动作

固定版本的上游代码为 OpenMD 注册了 **7 类动作、14 个基础任务**。地形、是否模拟齿隙和左右脚会产生不同任务。我们实际训练的是表中第一类。

| 任务 | 小鸭子要学什么 | 官方可下载的策略 |
|---|---|---|
| Velocity | 随前后、侧向、转向速度指令移动 | OpenMD_walk.onnx |
| StandUp | 从指定初始姿态起立并站稳 | 有独立训练任务 |
| VelStand | 行走，并在跌倒后恢复 | OpenMD_stand.onnx 来自此类任务，官方放在站立槽 |
| SitStand | 按指令坐下、再站起 | OpenMD_sitstand.onnx |
| GroundPick | 俯身用喙触地，再起身 | OpenMD_ground_pick.onnx |
| BallKick | 用指定的左脚或右脚踢球 | OpenMD_kick_right.onnx；左踢可自行训练 |
| Roulade | 向前滚翻并落地 | OpenMD_roulade.onnx |

选新动作时，先核对对应的任务 ID 和机器人场景，再加载匹配的权重。当前仓库的权重回放服务为带齿隙行走任务配置。[上游任务与物理模型对照](https://github.com/JoyandAI/microduck_rl/blob/c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77/docs/OpenMicroDuck_retrain_guide.md) · [官方六个 ONNX 文件](https://github.com/JoyandAI/OpenMicroDuck/tree/b68c608e65d55a064b5d9e27f97d84e905862bdc/policies)
