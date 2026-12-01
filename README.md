<a id="home"></a>

# OpenMicroDuck 学习指南 · 让一只虚拟小鸭子学走路

## 仿真录像

每一行是同一个动作，从左到右依次展示训练 100、1000、10000 次后的真实 MuJoCo 回放。动图循环播放，点击可打开原始 MP4。「待归档」表示该阶段的录像尚未发布。

| 平地动作 | 100 次 PPO 更新 | 1000 次 PPO 更新 | 10000 次 PPO 更新 |
|---|---|---|---|
| 倒地起身 | [![standup-100 · 面朝下起身 · 6 秒](runs/2026-11-30-flat-skills/standup-100.gif)](runs/2026-11-30-flat-skills/standup-100.mp4) | [![standup-1000 · 面朝下起身 · 6 秒](runs/2026-11-30-flat-skills/standup-1000.gif)](runs/2026-11-30-flat-skills/standup-1000.mp4) | [![standup-10000 · 回放 · 6 秒](runs/2026-11-30-flat-skills/standup-10000.gif)](runs/2026-11-30-flat-skills/standup-10000.mp4) |
| 坐下与站起 | [![sitstand-100 · 回放 · 8.04 秒](runs/2026-11-30-flat-skills/sitstand-100.gif)](runs/2026-11-30-flat-skills/sitstand-100.mp4) | [![sitstand-1000 · 回放 · 8.04 秒](runs/2026-11-30-flat-skills/sitstand-1000.gif)](runs/2026-11-30-flat-skills/sitstand-1000.mp4) | [![sitstand-10000 · 回放 · 8.04 秒](runs/2026-11-30-flat-skills/sitstand-10000.gif)](runs/2026-11-30-flat-skills/sitstand-10000.mp4) |
| 平地行走 | [![walk-100 · 回放 · 1.8 秒](runs/2026-11-30-flat-skills/walk-100.gif)](runs/2026-11-30-flat-skills/walk-100.mp4) | [![walk-1000 · 回放 · 8.04 秒](runs/2026-11-30-flat-skills/walk-1000.gif)](runs/2026-11-30-flat-skills/walk-1000.mp4) | [![walk-10000 · 回放 · 8.04 秒](runs/2026-11-30-flat-skills/walk-10000.gif)](runs/2026-11-30-flat-skills/walk-10000.mp4) |
| 地面拾取 | [![groundpick-100 · 回放 · 0.24 秒](runs/2026-11-30-flat-skills/groundpick-100.gif)](runs/2026-11-30-flat-skills/groundpick-100.mp4) | [![groundpick-1000 · 回放 · 8.04 秒](runs/2026-11-30-flat-skills/groundpick-1000.gif)](runs/2026-11-30-flat-skills/groundpick-1000.mp4) | 待归档 |
| 右脚踢球 | 待归档 | 待归档 | 待归档 |
| 左脚踢球 | 待归档 | 待归档 | 待归档 |
| 前滚翻 | 待归档 | 待归档 | 待归档 |
| 行走与跌倒恢复 | 待归档 | 待归档 | 待归档 |

**坐站追加实验（累计 15000 次更新）**。以 `sitstand/model_9999.pt` 为起点，在物理 GPU 1 上继续同一任务，1024 个环境、seed 42，追加 5000 次 PPO 更新。训练日志使用从零开始的编号 10000 至 14999。最终录像显示 STAND/SIT 指令和机身高度。[续训代码](scripts/resume_sitstand.py) · [录像代码](scripts/render_flat_skill.py)

```bash
cd /home/students/user/myf/OpenMicroDuck-Lab
systemd-run --user --unit=openmd-sitstand-15000 \
  --setenv=CUDA_VISIBLE_DEVICES=1 --setenv=OMP_NUM_THREADS=4 \
  --setenv=PYTHONUNBUFFERED=1 --setenv=MUJOCO_GL=egl --setenv=WANDB_MODE=offline \
  "$PWD/microduck_rl/.venv/bin/python" "$PWD/scripts/resume_sitstand.py"
journalctl --user -u openmd-sitstand-15000 -f
```

**GPU 1 同卡并行**。坐站续训期间，前滚翻作为独立进程使用同一张卡，分别保存模型和日志。前滚翻仍使用 1024 个环境、seed 42，展示 100、1000、10000 次更新。该次运行的启动命令如下。

```bash
cd /home/students/user/myf/OpenMicroDuck-Lab
mkdir -p runs/flat_1024_s42_10000/roulade
systemd-run --user --unit=openmd-roulade-gpu1 \
  --property=StandardOutput=append:"$PWD/runs/flat_1024_s42_10000/roulade/train.log" \
  --property=StandardError=inherit --setenv=CUDA_VISIBLE_DEVICES=1 \
  "$PWD/microduck_rl/.venv/bin/python" "$PWD/scripts/train_flat_skills.py" roulade
```

较早的行走实验有两段完整录像：

- [5 轮策略的三次跌倒回放](runs/2026-11-28-a100-smoke/replay/openmd-smoke.mp4)，逐次展示原速与慢动作。
- [5 轮、300 轮和官方权重的并排行走对照](runs/2026-11-28-a100-300/compare.mp4)，也可先看[前 4 秒动图](runs/2026-11-28-a100-300/compare-preview.gif)。

## 学习导航

| 想做什么 | 本页说明 | 对应代码 |
|---|---|---|
| 跑八个动作、选择展示轮次 | [训练命令与权重编号](#skills) | [训练调度](scripts/train_flat_skills.py) |
| 用自己的权重看小鸭子动起来 | [分阶段回放](#skills-4) · [网页使用与维护](#gallery) | [MuJoCo 录像](scripts/render_flat_skill.py) · [录像队列](scripts/render_flat_queue.sh) · [网页播放器](services/policy-gallery/viewer.py) |
| 从头学 PPO、搭环境并跑第一次训练 | [入门四课](#lessons) · [环境配置](#environment) · [5 轮实测记录](#smoke) | [5 轮启动脚本](runs/2026-11-28-a100-smoke/train.sh) · [权重校验](runs/2026-11-28-a100-smoke/validate.py) |
| 理解走偏、奖励和 loss | [奖励权重与算例](#rewards) · [300 轮评估](#walk300) | [训练参数](runs/2026-11-28-a100-300/params/env.yaml) · [轨迹绘图](runs/2026-11-28-a100-300/plot_paths.py) · [loss 绘图](runs/2026-11-28-a100-300/plot_training.py) |
| 查最初的硬件验证 | [Radxa 系统](#archive-01) · [总线供电](#archive-02) · [ID 扫描记录](#archive-03) | [当时使用的只读扫描脚本](scripts/scan_hd1910.py) |


**实验环境** · Linux x86_64，单张 NVIDIA A100 40 GB，Python 3.12.3，PyTorch 2.9.1+cu128，MuJoCo 3.10.0。小鸭子在带关节齿隙的平地模型上以 50 Hz 学习行走。[环境配置、安装命令与 GPU 验证](#environment)

**服务器工作目录**：登录 A100 后执行 `cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl`。早期 5 轮和 300 轮行走实验直接调用该目录下的 `.venv/bin/train`，结果保存在 `logs/rsl_rl/openmd_velocity/`。[可复制的训练命令](#lessons-3)

给同一只虚拟小鸭子换三个“大脑”，从相同姿势出发，都让它以 **0.20 米/秒**往前走。左边的鸭子练过 5 轮，很快向前栽倒；中间的练过 300 轮，已经能迈步；右边用的是 JoyandAI 发布的行走策略。**先看脚，再看它最终朝哪个方向走。** [观看三种权重的并排视频](runs/2026-11-28-a100-300/compare.mp4)

[![同一出发姿态下，左边 5 轮小鸭子触发跌倒后停帧，中间 300 轮和右边官方策略继续迈步](runs/2026-11-28-a100-300/compare-preview.gif)](runs/2026-11-28-a100-300/compare.mp4)

上图截取自实际 MuJoCo 闭环回放，按原速循环前 4 秒。每只小鸭子每隔 0.02 秒用自己的 ONNX 权重决定下一步动作。完整 MP4 含半速回放，也可单独看[5 轮权重的三次跌倒录像](runs/2026-11-28-a100-smoke/replay/openmd-smoke.mp4)。

<a id="home-1"></a>

## 从上方看，小鸭子偏到哪里了？

![三次 4 秒闭环回放的机身俯视轨迹；蓝线为 300 轮，绿线为官方，橙线为 5 轮](runs/2026-11-28-a100-300/walking-paths.png)

横轴向右是出发时的正前方，虚线是直行参考线；曲线向下表示偏到小鸭子的右侧。看第三次回放的蓝线：300 轮策略在第 1、2、4 秒分别右偏约 **5、12、25 厘米**，全程保持站立。小箭头给出每整秒的机身朝向，帮助区分“身体朝哪边”和“机身实际移向哪边”。[查看 32 个环境的终点分布与轨迹读法](#walk300-4)

**走偏了怎么扣分？** 这次配方按机身的瞬时平移、转动速度给跟踪分。起始直线的横向距离用于评估，未单独加入训练奖励。[小鸭子的评分表：实际权重与单步算例](#rewards)

<a id="home-2"></a>

## 300 轮 PPO 学到了什么？

![300 轮 TensorBoard 实测曲线，依次为策略损失、价值损失、平均回报和平均回合长度](runs/2026-11-28-a100-300/training-curves.png)

浅线是每轮记录，深线是最近 20 轮的平均值。右上图的价值损失上升，同时下排的平均回报和回合长度也在增长。最直接的检验是把权重放回仿真：在相同的 0.20 米/秒直行指令下，300 轮权重的 **32/32** 个环境都撑满 10 秒，但沿起始方向的速度中位数只有 **0.034 米/秒**；官方权重同样 **32/32** 撑满，速度为 **0.115 米/秒**。这只鸭子学会了保持平衡，直行能力还有差距。[怎样结合 loss 和步态判断训练稳定性](#walk300-1)

<a id="home-3"></a>

## 从哪里开始学

这是基于 JoyandAI OpenMicroDuck 的中文实验学习指南。只用 GitHub 就能学完下面四课、下载视频和检查实验数据。亲自训练时才需要 NVIDIA GPU 服务器。

| 学习顺序 | 动手做什么 | 学完能回答什么 |
|---|---|---|
| 1 · [看小鸭子摔倒](#lessons-1) | 看第一个试验的原速和慢动作，再找到终止时间 | 录像为什么停在这一帧？ |
| 2 · [理解 PPO](#lessons-2) | 跟着一次采样、评分、更新，算出这批经验有多少步 | 人写了哪些规则，小鸭子自己学了什么？ |
| 3 · [复现一次训练](#lessons-3) | 对照 5 轮冒烟测试和 300 轮实验，找到命令、日志、PT 和 ONNX | 如何确认程序跑完、权重可用？ |
| 4 · [判断走得好不好](#lessons-4) | 在相同条件下比较自训练和官方权重 | 一只鸭子走满 10 秒，为什么仍可能走不直？ |

想看走路以外的动作，可直接翻到[七类动作与官方权重](#lessons-5)。在实验室网络内，可通过[交互式回放服务说明](#gallery)切换权重、旋转视角、暂停和逐帧观察。校外查看上面的 MP4 即可。

<a id="home-4"></a>

## 仓库里有什么

| 想找的材料 | 入口 |
|---|---|
| 实际运行的命令、包版本和数值检查 | [A100 上的 5 轮实验](#smoke) |
| 32 个环境的对照结果、训练配置与模型 | [300 轮训练与官方行走权重对照](#walk300) |
| 如何从 ONNX 得到一段闭环仿真录像 | [回放脚本与录制记录](#replay) |
| 项目最初如何从开机走到硬件通信成功 | [Debian 与 SSH](#archive-01) → [HAT 与供电](#archive-02) → [舵机响应记录](#archive-03) → [运行时诊断](#archive-04) |
| 实验准备与排障 | [GPU 资源预检实例](#preflight) · [实验准备手册](#archive-05) · [排障记录](#archive-06) |

**硬件进度。** Radxa 已启动 Debian；接入匹配的 7.4 V 电池后，相同的只读 PING 扫描得到 15 个预期舵机 ID 和桥接模块地址 200 的响应。IMU 数据质量、关节控制和真实运动仍待验证，板端运行时服务也尚待修复。外壳损坏期间，本指南的训练、评估和回放全部在仿真中进行。

机器人设计与预训练权重来自 [JoyandAI/OpenMicroDuck](https://github.com/JoyandAI/OpenMicroDuck/tree/b68c608e65d55a064b5d9e27f97d84e905862bdc)。训练使用 [JoyandAI/microduck_rl 的固定提交](https://github.com/JoyandAI/microduck_rl/tree/c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77)。本仓库记录本实验室的复现过程、测量结果和回放工具。

<a id="skills"></a>

## 在 MuJoCo 中比较同一个动作训练到第 100、1000、10000 次的表现

本批次使用 JoyandAI 的 `openmd-training` 分支，提交为 `c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77`。每个动作单独训练一套策略。服务器逐个运行起身、坐站、带传动间隙的行走、地面拾取、右脚踢球、左脚踢球、前滚翻，以及带传动间隙的行走与起身联合任务。联合任务的模仿学习采用同批起身、行走任务的最终 checkpoint 作为两位教师。

<a id="skills-1"></a>

### 启动一次完整队列

服务器上的训练环境见 [环境配置](#environment)。仓库的 `scripts/train_flat_skills.py` 应位于下列项目根目录的 scripts 子目录。先检查 GPU 和磁盘，确认 GPU 0 可用；已经启动队列时使用下一节的查看命令。

```bash
cd /home/students/user/myf/OpenMicroDuck-Lab
nvidia-smi
df -h .
systemd-run --user --unit=openmd-flat-skills-10000-s42 \
  "$PWD/microduck_rl/.venv/bin/python" "$PWD/scripts/train_flat_skills.py" all
```

每个子进程调用上游的 `run_train`，使用对应任务的默认奖励、仿真和学习配置，覆盖为 1024 个并行环境、seed 42、10000 次更新、仅在三个展示节点保存以及 TensorBoard 日志。新目录保存一条连续训练的各个阶段。这里选择固定训练预算，便于比较，收敛情况需要用单独评估判断。

<a id="skills-2"></a>

### 查看实际进度和产物

```bash
cd /home/students/user/myf/OpenMicroDuck-Lab
journalctl --user -u openmd-flat-skills-10000-s42 -n 20 --no-pager
tail -n 60 runs/flat_1024_s42_10000/standup/train.log
find runs/flat_1024_s42_10000 -name 'update_*.onnx' | sort
```

将 `standup` 换成 `sitstand`、`walk`、`groundpick`、`rightkick`、`leftkick`、`roulade` 或 `velstand` 即可查看对应日志。每个动作的子目录保存完整训练输出、TensorBoard 事件、参数和模型。RSL-RL 从零编号；更新 100 次得到 `model_99.pt`，更新 1000 次得到 `model_999.pt`，更新 10000 次得到 `model_9999.pt`。对应 ONNX 按实际更新次数命名为 `update_100.onnx`、`update_1000.onnx` 和 `update_10000.onnx`。队列检查三组文件并在正常退出后写入 `complete`。服务日志记录每项退出码。

<a id="skills-3"></a>

### 怎么看动作有没有学会

用相同的初始姿势和指令比较三个阶段，再换一组随机初始条件复测。起身看不同倒地朝向的起身成功率和起身后保持站立的时间；坐站看两种指令的成功率；行走看速度误差、横向偏移和摔倒率；联合任务同时看行走和跌倒恢复。踢球看命中率与球沿目标方向的位移；拾取看拾取成功率；前滚翻看是否完成整圈且恢复平衡。TensorBoard 的平均回报和 loss 用来解释学习过程，动作质量要从对应任务的回放和数值评估确认。

<a id="skills-4"></a>

### 在网页里看同一动作的三个阶段

在已连接实验室服务器转发的 Mac 上打开 [仿真回放页](http://127.0.0.1:18760/)，展开“八个动作 · 分阶段仿真录像”，先选“策略类型”，再选该动作的“权重文件”（例如 `update_1000.onnx`）。播放器显示该权重生成的录像。每段录像用对应任务的 MuJoCo 模型、该阶段的 ONNX 和 seed 42 重新运行一次，最多 8 秒，回合提前结束就停止录制。起身使用面朝下的初始条件。一个固定起点的录像可以说明这一次尝试发生了什么，估算成功率还需要更多初始条件。

后台的录像队列会在权重落盘后生成 MP4，网页只列出完整录像。复现时在项目根目录启动一次录像队列：

```bash
cd /home/students/user/myf/OpenMicroDuck-Lab
systemd-run --user --unit=openmd-flat-replay-10000 \
  /bin/bash "$PWD/scripts/render_flat_queue.sh"
```

已完成的首段实测录像为[倒地起身，第 100 次更新](runs/2026-11-30-flat-skills/standup-100.mp4)。此次面朝下回放共 6 秒。

<a id="lessons"></a>

## OpenMicroDuck 离线强化学习入门

这四课沿用同一个问题：给小鸭子一个前进指令，它能否保持平衡，并走向指定方向？前三个观察练习都能用仓库里已经保存的材料完成。

<a id="lessons-1"></a>

### 第一课：看一次跌倒

打开 [5 轮权重的三次回放](runs/2026-11-28-a100-smoke/replay/openmd-smoke.mp4)。每次先播原速，再播四分之一速。看第一次的最后半秒：头和躯干向前倾，脚下的支撑没有及时跟上。时间停在 1.06 秒时，仿真已经触发 `fell_over`。该任务以机身倾角超过 70° 作为跌倒判据，视频保留终止姿态。

**自己查一次。** 打开[三次试验的原始记录](runs/2026-11-28-a100-smoke/replay/results.json)，找第一条的 `seconds`、`forward_m` 和 `end`。机身沿初始朝向移动约 14 厘米，其中包含向前倾倒的位移。为什么只记录“往前移动了多远”容易高估这套策略？带着这个问题看第四课。

<a id="lessons-2"></a>

### 第二课：跟着一轮 PPO 训练走

假设指令是“向前走”。人定义小鸭子的身体、它能感觉到什么、怎样计分；具体怎样配合左右腿，由策略在仿真中试出来。

1. **看。** 每隔 0.02 秒仿真时间，策略网络（actor）读取 61 个数，包括姿态相关信息、关节状态、上一步动作和当前指令。
2. **动。** 策略给出 14 个关节动作。MuJoCo Warp 根据质量、接触、摩擦和 HD-1910 的执行器模型推进虚拟身体，得到下一步状态。
3. **评分。** 任务会检查速度跟踪、身体是否直立、动作变化是否过猛等。另一个网络（critic）估计从当前姿势出发通常能积累多少回报。例如，一步迈得很远，紧接着却摔倒，后面几步的结果也会影响对此动作的评价。
4. **学。** PPO 根据动作表现比预期好多少来更新策略，使表现较好的动作在类似状态下更可能出现。它用裁剪目标约束更新幅度。多个虚拟环境共享同一个策略，采完一批再一起更新。

**小鸭子走偏了会扣几分？** 侧向速度、正在转弯和已经偏离起始直线，在本次训练里有不同的评分结果。用直行指令算一小步，就能理解为什么会站稳却走偏。[实际奖励表、14 项权重与算例](#rewards)

**算一算。** 第一次实验有 64 个环境，每个环境每轮走 24 步，每轮共 1,536 步；5 轮共 7,680 步。扩大到 1,024 个环境后，300 轮共 7,372,800 步。在[配置](runs/2026-11-28-a100-300/params/agent.yaml)中找到 `num_steps_per_env`，再到[日志](runs/2026-11-28-a100-300/train.log)末尾核对 `Total steps`。

**代码从哪里来？** JoyandAI 的训练工程选择小鸭子模型、任务和奖励，MJLab 组织仿真，RSL-RL 执行 PPO 更新。实验室编写启动、归档和回放工具。想读论文可以先看第 3 节的图 1 理解裁剪，再用第 5 节 Algorithm 1 对照上面四步。[上游训练配置](https://github.com/JoyandAI/microduck_rl/blob/c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77/src/mjlab_microduck/tasks/openmd_env_cfg.py) · [PPO 原论文](https://arxiv.org/pdf/1707.06347)

<a id="lessons-3"></a>

### 第三课：复现训练并验收权重

实验室 A100 服务器已配好训练环境。登录后可直接执行下方代码块；若是首次搭建，先按[环境配置与安装指南](#environment)安装并验证依赖。

下面是 5 轮实验的核心训练调用；完整脚本还记录 GPU 占用、起止时间和退出码。[实际启动脚本](runs/2026-11-28-a100-smoke/train.sh)

```bash
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
CUDA_VISIBLE_DEVICES=0 OMP_NUM_THREADS=4 PYTHONUNBUFFERED=1 \
  .venv/bin/train Mjlab-Velocity-Flat-Backlash-OpenMD \
  --env.scene.num-envs 64 --agent.max-iterations 5 \
  --agent.seed 42 --agent.logger tensorboard --agent.run-name smoke_a100_64x5_s42
```

上例使用本次实验分配到的 GPU 0。复现时将编号换成获分配的卡。任务名中的 `Flat` 表示平地，`Backlash` 表示模拟传动齿隙，`OpenMD` 选择这只 HD-1910 小鸭子。

| 验收问题 | 实际可以检查什么 |
|---|---|
| 五轮是否跑完？ | 看日志中的迭代 0 至 4、累计步数 7,680，以及[退出码](runs/2026-11-28-a100-smoke/exit.txt)。 |
| 更新过程有没有数值异常？ | [全量标量](runs/2026-11-28-a100-smoke/scalars.json)中五轮的 `Episode_Termination/nan_state` 均为 0；[校验记录](runs/2026-11-28-a100-smoke/validation.txt)还检查了 checkpoint 张量。 |
| 哪个文件用来继续训练？ | [model_4.pt](runs/2026-11-28-a100-smoke/model_4.pt) 保存 actor、critic 和优化器等状态。编号从 0 开始，所以 4 对应第 5 轮。 |
| 哪个文件给模拟器选择动作？ | [policy.onnx](runs/2026-11-28-a100-smoke/policy.onnx) 用于推理，带观测归一化；[接口检查](runs/2026-11-28-a100-smoke/onnx-check.txt)验证了单个环境的输入形状为 1 × 61、输出为 1 × 14。 |

完成以上验收后，下一步是让策略在仿真里实际控制小鸭子。每一步都把动作执行后的**新状态**送回同一策略，这叫闭环回放。[闭环回放实现](runs/2026-11-28-a100-smoke/replay/simulate.py) · [扩大至 300 轮的实际命令](runs/2026-11-28-a100-300/train.sh)

<a id="lessons-4"></a>

### 第四课：用同一把尺比较步态

打开[并排录像](runs/2026-11-28-a100-300/compare.mp4)。再看下面的另一组实验：三套权重都接收相同的 0.20 米/秒前进指令，横移和转向指令为零，32 个环境各观察最多 10 秒。前向速度沿出发时的朝向计算。

| 权重 | 满 10 秒的环境 | 前向速度中位数 | 有效速度样本数 |
|---|---:|---:|---:|
| 自训练 5 轮 | 17/32 | 0.00063 米/秒 | 19 |
| 自训练 300 轮 | 32/32 | 0.03380 米/秒 | 32 |
| JoyandAI 行走 m9999 | 32/32 | 0.11514 米/秒 | 32 |

**读表练习。** 300 轮与官方策略都撑满了 10 秒，为什么向前速度差这么多？查看[300 轮的逐环境结果](runs/2026-11-28-a100-300/eval-300.json)中的 `heading_change_deg`。300 轮组的末端绝对航向变化中位数约 101°，官方组约 32°。一只鸭子可以稳稳地迈步，却逐渐转向侧面。存活数、沿初始方向的位移和航向要放在一起读。

5 轮组只有 19 条轨迹持续了至少 5 秒，满足上游脚本的速度统计条件；存活统计仍包含全部 32 条。视频展示一条轨迹，批量测试反映这组初始条件下的分布。以上结果只覆盖固定指令的仿真直行。[完整评估设置与数据](#walk300)

<a id="lessons-5"></a>

### 还能学哪些动作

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

选新动作时，先核对对应的任务 ID 和机器人场景，再加载匹配的权重。网页的交互式三维轨迹使用带齿隙的行走任务。八种动作的分阶段录像各自使用对应的任务环境。[上游任务与物理模型对照](https://github.com/JoyandAI/microduck_rl/blob/c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77/docs/OpenMicroDuck_retrain_guide.md) · [官方六个 ONNX 文件](https://github.com/JoyandAI/OpenMicroDuck/tree/b68c608e65d55a064b5d9e27f97d84e905862bdc/policies)

八种平地动作的训练命令、权重编号和评估方法见[多动作训练指南](#skills)。

<a id="environment"></a>

## 复现实验的环境配置

本页记录 2026-11-28 两次 OpenMD 行走训练实际使用的环境。阅读视频、轨迹和曲线只需要浏览器；以下步骤用于在 NVIDIA Linux 服务器上重新训练。Radxa 上的 Debian 与舵机通信工具属于硬件实验。

<a id="environment-1"></a>

### 训练机和软件版本

| 组件 | 本次实测配置 |
|---|---|
| 服务器 | Linux x86_64；两张 NVIDIA A100 PCIe 40 GB，训练绑定其中一张。归档记录未采集服务器的 Linux 发行版小版本。 |
| NVIDIA 驱动 | 580.178.04；驱动报告 CUDA 兼容版本 13.0 |
| Python 与包管理 | CPython 3.12.3、uv 0.13.10；训练工程使用独立的 `.venv` |
| 深度学习 | PyTorch 2.9.1+cu128，PyTorch 报告 CUDA 12.8 |
| 物理仿真 | MuJoCo 3.10.0、mujoco-warp 3.8.1、warp-lang 1.12.0；Warp 启动日志报告 CUDA Toolkit 12.9 |
| 环境与训练算法 | MJLab 1.3.0、rsl-rl-lib 5.0.1；BAM 使用训练仓库内的 `vendor/bam` |
| 推理与日志 | ONNX Runtime 1.24.4、TensorBoard 2.20.0、NumPy 2.4.1 |

驱动、PyTorch 和 Warp 各自报告的 CUDA 版本描述不同层次。复现时可分别对照驱动输出、PyTorch 的实际 CUDA 运算和 Warp 启动信息。[GPU 快照](runs/2026-11-28-a100-smoke/pretrain-gpu.txt) · [完整依赖清单](runs/2026-11-28-a100-smoke/packages.txt) · [安装日志](runs/2026-11-28-a100-smoke/setup.log) · [训练启动日志](runs/2026-11-28-a100-smoke/train.log)

<a id="environment-2"></a>

### 已迁移的实验服务器

现有源码、依赖和权重已迁到 `/home/students/user/myf/OpenMicroDuck-Lab`。登录服务器后可直接使用已有虚拟环境：

```bash
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
pwd -P
.venv/bin/python --version
```

接着运行[第三课的训练命令](#lessons-3)。以下安装段供首次搭建新的训练环境时使用。

<a id="environment-3"></a>

### 首次安装

先执行 `uname -m`、`nvidia-smi` 和 `df -h .`，确认 CPU 架构、获分配的 GPU 和目录余量。以下命令从可写目录执行，使用上游仓库的固定提交、系统 Python 3.12 和项目专用缓存。若 PATH 中尚无 uv，可先按[本次实验的安装记录](#smoke)把 uv 安装到项目目录。

```bash
mkdir -p /home/students/user/myf/OpenMicroDuck-Lab
cd /home/students/user/myf/OpenMicroDuck-Lab
git clone --single-branch --branch openmd-training https://github.com/JoyandAI/microduck_rl.git
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
git checkout --detach c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77
python3.12 --version
uv --version
export UV_CACHE_DIR="$PWD/../uv-cache"
export UV_PYTHON_PREFERENCE=only-system
bash scripts/autodl_setup.sh --upstream --task Mjlab-Velocity-Flat-Backlash-OpenMD
uv pip install --python .venv/bin/python --no-deps -e .
uv pip check --python .venv/bin/python
```

接着验证训练进程能在所选 GPU 上创建张量，并检查任务注册。示例沿用实验时分配的物理 GPU 0。

```bash
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
export CUDA_VISIBLE_DEVICES=0
.venv/bin/python -c 'import torch; print(torch.__version__, torch.version.cuda, torch.cuda.get_device_name(0), torch.ones(1, device="cuda"))'
.venv/bin/python scripts/check_openmd_training.py --registered-task Mjlab-Velocity-Flat-Backlash-OpenMD
```

本次安装中 `uv pip check` 通过，任务预检识别出 HD-1910 m6，行走任务绑定 `get_openmd_walk_backlash_spec`。完成预检后，可接着运行[第三课的 5 轮冒烟测试](#lessons-3)。[原始预检输出](runs/2026-11-28-a100-smoke/task-check.txt)

<a id="environment-4"></a>

### 小鸭子在哪种仿真环境里训练？

| 配置 | 本次实验的实际取值及含义 |
|---|---|
| 地形与任务 | `Mjlab-Velocity-Flat-Backlash-OpenMD`，平面地形，关节模型包含传动齿隙 |
| 执行器 | HD-1910，BAM m6；仿真配置 `kp_fw=5`、`vin_range=(7.1, 7.9)` V |
| 时间尺度 | 物理步长 0.005 秒；每 4 个物理步更新一次动作，即策略以 50 Hz 控制 |
| 策略与回合 | Actor 读取 61 维观测，输出 14 维动作；训练回合上限 20 秒，机身倾斜超过 70° 触发跌倒终止 |
| 训练指令 | 平面速度配置范围为前后 −0.4 至 0.4 m/s、左右 −0.3 至 0.3 m/s，转向角速度 −1 至 1 rad/s；速度命令重采样间隔为 3 至 8 秒 |
| 两次训练 | 64 个环境 × 5 轮与 1,024 个环境 × 300 轮；均使用 seed 42，每环境每轮采样 24 步 |

俯视轨迹的直行评估使用同一任务的 `play` 配置，把前进指令固定为 **0.20 m/s**，横移、转向、头身指令固定为零，移除外加推扰。三次单环境回放各观察最多 4 秒并保存逐帧姿态；另一组用 32 个环境各观察最多 10 秒，保存位移与航向统计。这解释了为什么评估图中有一条固定的直行参考线，而训练本身覆盖多个指令方向。[训练环境参数](runs/2026-11-28-a100-300/params/env.yaml) · [PPO 参数](runs/2026-11-28-a100-300/params/agent.yaml) · [回放配置](services/policy-gallery/evaluate.py) · [32 环境评估命令](runs/2026-11-28-a100-300/test-straight.sh)

<a id="rewards"></a>

## 小鸭子走路，究竟怎样打分？

给小鸭子下一个指令：“每秒向前走 20 厘米，别横移，也别转弯。”如果它边走边向右拐，训练程序能察觉**此刻正在转弯**；如果它已经拐偏、随后沿新方向笔直向前，速度跟踪这两项又可以拿满分。俯视图能清楚显示它离起跑线越来越远，但本次配方中，**到起始直线的距离和相对起始朝向的累计偏角都没有直接计分项**。这是读懂 300 轮实验最重要的一点。[实际奖励配置](runs/2026-11-28-a100-300/params/env.yaml#L1609) · [俯视轨迹与终点分布](#walk300-4)

<a id="rewards-1"></a>

### 算给你看：同样是“走偏”，少拿多少分？

每隔 **0.02 秒**打一次分。程序先算各项原始值，再乘各自权重和 0.02，最后相加。正权重项目做得差会少拿奖励；负权重项目按代价大小减分。下面只算两项速度分，假设所有未提及的速度分量都准确、身体没有上下颠簸或横滚俯仰。数字是按配置代入公式的例子，实际回放还会同时产生其他分项。

| 这 0.02 秒里发生了什么 | 平移跟踪得分 | 转动跟踪得分 | 与理想情况的差别 |
|---|---:|---:|---|
| 沿机身前方 0.20 m/s，无侧移，无转动 | 0.04000 | 0.04000 | 两项都拿满 |
| 前进速度正确，但另有 0.10 m/s 的机身侧向速度 | 0.03619 | 0.04000 | 这一小步少拿约 0.00381 分 |
| 平移正确，但持续以 0.10 rad/s 缓慢转弯 | 0.04000 | 0.03921 | 这一小步少拿约 0.00079 分；持续 10 秒就能转过约 57° |
| 已经偏航 30°、位于起始直线右侧 25 厘米，此刻沿机身前方以 0.20 m/s 匀速走，转速为零 | 0.04000 | 0.04000 | 单凭已经累积的偏角和偏移，这两项都不会再少分 |

计算依据：在机身坐标系中，平移跟踪原始值为 `exp(−[(vx−指令vx)² + (vy−指令vy)² + vz²] / 0.1)`；转动跟踪为 `exp(−[ωx² + ωy² + (ωz−指令ωz)²] / 0.5)`。两项权重都是 +2，所以各自每步最多贡献 0.04 分。直行评估固定转速指令为零；训练中有转向指令时，按指令转弯也能得高分。[MJLab 1.3.0 两项跟踪函数](https://github.com/mujocolab/mjlab/blob/v1.3.0/src/mjlab/tasks/velocity/mdp/rewards.py#L27-L64) · [上游奖励累加实现](https://github.com/mujocolab/mjlab/blob/v1.3.0/src/mjlab/managers/reward_manager.py)

<a id="rewards-2"></a>

### 这次实际生效的 14 项

下面对应 A100 的 1,024 环境 × 300 轮实验。权重乘到的量各有单位和范围，比较两项的实际影响还要看原始值。最后一列直接摘自第 300 轮日志，保留日志精度。记录器在环境重置时汇总已加权、已乘时间步的分项，并按配置的最长回合时长 20 秒归一化；因此这一列和上面算的单步得分口径不同。[训练日志末轮](runs/2026-11-28-a100-300/train.log#L18536) · [项目头颈奖励源码](https://github.com/JoyandAI/microduck_rl/blob/c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77/src/mjlab_microduck/tasks/mdp.py#L5808)

| 配置项 | 实际权重 | 用通俗的话说 | 末轮 Episode_Reward |
|---|---:|---|---:|
| `track_linear_velocity` | +2.0 | 机身前后、左右速度越接近指令越好，上下颠簸也会少得分。 | 0.1693 |
| `track_angular_velocity` | +2.0 | 转弯速度要跟上指令，同时尽量少做横滚、俯仰旋转。 | 0.0083 |
| `upright` | +2.0 | 躯干越接近竖直越好。站直后原地换个朝向，仍可获得同样的直立分。 | 0.3075 |
| `pose` | +1.0 | 腿部主动关节靠近参考姿势得分；站立和行走使用不同容差。 | 0.0189 |
| `body_ang_vel` | −0.05 | 躯干绕世界水平两轴摇晃得越快，扣得越多。该项只取水平两轴。 | −0.0858 |
| `angular_momentum` | −0.02 | 全身角动量的模长平方越大，扣得越多。 | −0.0000 |
| `dof_pos_limits` | −1.0 | 主动关节角度越过软限位时，按越界量扣分。 | −0.0154 |
| `action_rate_l2` | −0.1 | 相邻两次关节动作指令突变，按差值的平方和扣分。 | −0.2398 |
| `air_time` | +3.0 | 有运动指令时，每只脚当前连续离地时间落在 0.125 至 0.30 秒的开区间内，就在该控制步计奖。 | 0.2778 |
| `foot_clearance` | −2.0 | 活动时脚偏离目标离地高度 2 厘米会产生代价，按脚的水平速度加权。 | −0.0051 |
| `foot_swing_height` | −0.25 | 落脚时回看本次摆动的最高点，按其相对 2 厘米目标的误差平方扣分。 | −0.0215 |
| `foot_slip` | −0.1 | 有运动指令时，接地脚仍在水平滑动，按脚的水平速度平方扣分。 | −0.0005 |
| `self_collisions` | −1.0 | 自碰撞传感器报告身体部件互撞时，产生碰撞代价。 | −0.0000 |
| `head_pose_tracking` | +2.0 | 四个头颈关节分别跟踪指令角度，取四项得分的平均；带齿隙时按输出端角度计算。 | 0.3963 |

日志里的 −0.0000 是四位小数显示值。动作变化惩罚有分阶段配置，首次加重是在每环境走到 12,000 步（第 500 轮）后；此次 300 轮内记录的权重始终为 −0.1。另外五个已配置项 `body_pose_tracking`、`head_pose_bias`、`head_motion`、`head_droop`、`head_forward` 在此次运行的权重均为 0。注意单独的头颈指令跟踪项仍然是 +2。

<a id="rewards-3"></a>

### 为什么站稳了，还会走偏？

直立分看身体有没有倾倒，瞬时速度分看这一刻怎样移动，俯视图看的是几百个控制步累积的位置。缓慢、持续的小转速每步只损失少量跟踪分，却能累积成很大的偏航。即使当下转速已回到零，先前形成的航向误差仍会把后续的前进投影到起始直线的一侧。训练配置里有 `yaw_dc_abs` 和 `yaw_dc_signed`，它们位于 **metrics**，用于观察转向漂移；超过约 70° 的机身倾斜则属于 **terminations**，会结束回合，失去后续得分机会。这里的 70° 指机身倒向地面的倾角，水平转身 70° 不会因此触发跌倒。

在固定直行指令下，300 轮策略 32/32 次都走满 10 秒，绝对横向位移中位数仍约 0.72 米。奖励的设计解释了“平衡好、方向差”为何可以同时发生。要量出哪一个奖励项对偏航影响最大，还需要固定训练预算和种子、仅改变该项后重新训练对照。[逐环境评估数据](runs/2026-11-28-a100-300/eval-300.json)

<a id="walk300"></a>

## OpenMD 行走训练与官方策略对照

2026-11-28，在 A100 上从头训练 OpenMD 带回差行走任务，1,024 个环境，300 轮，seed 42，24 步/环境/轮，共 7,372,800 个环境步。源码为 JoyandAI/microduck_rl 的 openmd-training 提交 c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77。训练仓库工作树干净，PPO 和奖励配置沿用上游。本次增加并行采样规模与迭代数。训练器记录的学习循环 10 分 57 秒。全部 TensorBoard 标量有限，300 轮 nan_state 均为零。训练平均回报由首轮 −0.392 变为末轮 15.900，训练平均回合长度由 23.53 步变为 234.37 步。检查了四个 checkpoint 内的数值张量及自动导出的 ONNX。实际训练脚本、配置、完整训练日志、TensorBoard 事件、模型及散列均在本目录。

~~~bash
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
CUDA_VISIBLE_DEVICES=0 OMP_NUM_THREADS=4 PYTHONUNBUFFERED=1 \
  .venv/bin/train Mjlab-Velocity-Flat-Backlash-OpenMD \
  --env.scene.num-envs 1024 --agent.max-iterations 300 \
  --agent.seed 42 --agent.save-interval 100 \
  --agent.logger tensorboard --agent.run-name walk_a100_1024x300_s42
~~~

<a id="walk300-1"></a>

### 怎样读这次的 PPO loss

![从本次 TensorBoard 事件文件绘制的四项训练指标](runs/2026-11-28-a100-300/training-curves.png)

横轴是从 0 开始的 PPO 迭代编号，每一项都有 300 条实际记录。浅线保留逐轮波动，深线从第 20 个数据点开始，取截至当轮的最近 20 轮均值。

| TensorBoard 指标 | 第 1 轮 | 第 300 轮 | 最后 20 轮均值 | 该看什么 |
|---|---:|---:|---:|---|
| Loss/surrogate | −0.00025 | −0.01270 | −0.01311 | Actor 更新使用的裁剪策略损失；各轮使用新采到的数据，数值的正负和接近零的程度都不能单独衡量走路水平。 |
| Loss/value | 0.0427 | 0.4555 | 0.4764 | Critic 对训练回报目标的预测误差。策略、访问的姿态和回报目标随训练变化，需结合目标尺度与其他曲线解读。 |
| Train/mean_reward | −0.392 | 15.900 | 12.368 | 近期训练回合的平均累计回报。回合变长也会影响累计分数。 |
| Train/mean_episode_length | 23.53 | 234.37 | 186.66 | 近期训练回合平均持续的控制步数，50 步约为 1 秒仿真时间。 |

**数值有没有出问题？** 这 300 轮记录的 TensorBoard 标量均为有限值，每轮的 nan_state 均为 0，保存的四个 checkpoint 通过了张量有限性检查。这支持本次运行数值正常。[校验输出](runs/2026-11-28-a100-300/validation.txt)

**学习是否已经收敛？** 策略损失后段波动较小，但同时价值损失走高、回报和回合长度仍在变化。PPO 没有一个通用的“loss 低于多少就练好了”的阈值。仅凭这张图无法区分价值目标尺度变化与 critic 拟合变差各自的贡献。若要进一步判断策略更新幅度，可在后续训练记录实际 KL 散度（更新前后动作分布差多少）和裁剪比例（多少样本进入裁剪区间）；本次事件文件未记录这两项。

**走路稳不稳？** 给多个 checkpoint 同样的速度指令、相同的初始条件和观察时长，分别检查跌倒、前进速度与转向漂移。这里 300 轮权重在固定直行试验中存活 32/32，末端绝对航向变化中位数仍达 100.7°。这解释了为什么录像中“能连续迈步”和“准确走直”会得到不同结论。本次仅一个训练种子，跨种子训练稳定性仍需重复实验。

**复画这张图。** 在装有 TensorBoard、NumPy 和 Matplotlib 的 Python 环境中运行下方命令，脚本会读取旁边的原始事件文件，核验各曲线的迭代编号和有限性，并重新生成 PNG。[绘图脚本](runs/2026-11-28-a100-300/plot_training.py) · [原始事件文件](runs/2026-11-28-a100-300/events.out.tfevents.1795855854.a100)

```bash
python runs/2026-11-28-a100-300/plot_training.py
```

<a id="walk300-2"></a>

### 同条件对照

预训练对照来自 [JoyandAI 的 OpenMD_walk.onnx 与发布说明](https://github.com/JoyandAI/OpenMicroDuck/tree/b68c608e65d55a064b5d9e27f97d84e905862bdc/policies)。按官方 JSON 验证其 SHA-256 为 24267be20b81ecfea545512d1832f4c9a49d416dc35fde2314c8505760e99402。该文件对应行走 m9999。

三套权重均使用上游 scripts/eval_straightness.py，OpenMD 带回差 play 环境、指令 vx=0.2 m/s、vy=wz=0、头身指令固定为零，外加推扰移除；32 个环境、seed 42、无预热、10 秒窗口。详见 test-straight.sh 和三个 eval JSON（含逐环境结果）。该脚本以**初始朝向**衡量前进。速度样本要求至少观测 5 秒，未满足条件者仍计入存活率分母。末端航向为累计航向变化的绝对值；下表航向统计只含走满 10 秒的环境。

|权重|满 10 秒|前向速度中位数 m/s|有效速度样本|满时环境末端绝对航向变化中位数|
|---|---:|---:|---:|---:|
|5 轮|17/32|0.00063|19|10.0°|
|300 轮|32/32|0.03380|32|100.7°|
|JoyandAI m9999|32/32|0.11514|32|31.8°|

300 轮权重相较 5 轮提高了本次回放中的存活率，零转向指令下仍有明显偏航。官方权重在同一环境能持续前进，实测速度低于目标 0.2 m/s。有限的测试条件覆盖直行，不覆盖各种地形、转向和扰动。5 轮试验和 300 轮试验的并行环境数不同，无法逐项归因训练收益。当前训练配置中，动作变化惩罚的第一个后续阶段在每环境累计 12,000 步（500 轮）才触发；300 轮还处在其初期阶段。

<a id="walk300-3"></a>

### 观看短回放

gallery 保存各权重的三次 4 秒单环境固定指令回放及 qpos。compare.mp4 取每套权重的第一个试验，并排展示原速及半速动作。三条轨迹的初始 qpos 一致。某条轨迹提前触发 70° 倾斜终止条件时，该画面停在终止帧，标记 FALL / held。300 轮策略在这三次短窗口内均存活，分别前进 0.630、0.567、0.507 米；官方策略分别前进 0.512、0.477、0.483 米。短窗口和 32 环境测试的初始状态与长度不同，请结合 10 秒速度和航向数据解读。指标、公开权重和所有测试均来自离线仿真。

<a id="walk300-4"></a>

### 从俯视图读懂偏航和侧移

![同起点同朝向的逐帧机身轨迹](runs/2026-11-28-a100-300/walking-paths.png)

每幅图叠加一个试验的三套权重，第一幅与并排视频对应。用每次初始机身位置作原点，初始朝向作正前方，向左为正；横纵坐标均为米且等比例。曲线来自 50 Hz 的 MuJoCo 自由基座位置，箭头来自同帧机身四元数的水平朝向。叉号是跌倒终止，空心圆是走满 4 秒。曲线包含身体随步态的摆动。

第三次试验的 300 轮策略在 2 秒时前进约 26 厘米、向右偏约 12 厘米，机身朝向当时仅向右转约 3°；到 4 秒，前进约 51 厘米、右偏约 25 厘米，朝向右转约 21°。位置记录的是此前各步累积的位移，朝向描述的是这一帧的姿态，两者可以不同。前两次蓝线的侧移较小，末端朝向甚至向左，说明偏移的方向和幅度会随试验变化。轨迹可以定位失稳或偏移何时出现；要进一步判断某只脚是否打滑或某个关节是否引起偏移，还需要接触与关节时序证据。

![独立的 32 环境测试，三套权重各自的终点分布](runs/2026-11-28-a100-300/walking-endpoints.png)

第二张图使用另一组 10 秒评估，每个点代表一个环境。提前终止的标记画在上游评估器最后一次有效测量的位置。这组 JSON 只保存汇总位移和航向，因此只画终点。300 轮组的 32 次均走满 10 秒，绝对横向位移中位数约 **0.72 米**，累计航向变化绝对值中位数约 **101°**；官方组分别约 **0.38 米**和 **32°**。两组存活数相同，方向控制的差别在俯视图上更容易看到。

复画时在仓库根目录运行 `python runs/2026-11-28-a100-300/plot_paths.py`，需要 NumPy 与 Matplotlib。脚本逐条核对 9 条回放轨迹的时长和前进位移。[逐帧姿态](runs/2026-11-28-a100-300/gallery/) · [绘图脚本](runs/2026-11-28-a100-300/plot_paths.py) · [5 轮终点](runs/2026-11-28-a100-300/eval-5.json) · [300 轮终点](runs/2026-11-28-a100-300/eval-300.json) · [官方终点](runs/2026-11-28-a100-300/eval-official.json)

<a id="smoke"></a>

## OpenMD 行走 PPO 冒烟测试

2026-11-28 在一张 A100-PCIE-40GB 上完成 64 个仿真环境、5 次 PPO 迭代，seed 42。进程退出码 0。两张卡在安装前各占用 14 MiB，仅有 Xorg 图形进程。根分区和 /tmp 共用 2.9 TiB 文件系统，可用 1.6 TiB。驱动 580.178.04，Python 3.12.3，OpenMD 上游提交 c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77。

<a id="smoke-1"></a>

### 安装与执行

服务器实验根目录为 /home/students/user/myf/OpenMicroDuck-Lab。首次尝试用系统 Python 建 bootstrap 环境时缺少 ensurepip。随后用已有 Miniconda 的 pip 将 uv 装入项目专用目录，依赖按上游 uv.lock 安装。以下是成功使用的安装命令（在 microduck_rl 目录内执行）。

~~~bash
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
~/miniconda3/bin/python -m pip install --target ../bootstrap-tools -i https://pypi.org/simple uv
export PATH="$PWD/../bootstrap-tools/bin:$PATH" UV_CACHE_DIR="$PWD/../uv-cache" UV_PYTHON_PREFERENCE=only-system
bash scripts/autodl_setup.sh --upstream --task Mjlab-Velocity-Flat-Backlash-OpenMD
uv pip install --python .venv/bin/python --no-deps -e .
uv pip check --python .venv/bin/python
.venv/bin/python scripts/check_openmd_training.py
~~~

当时通过 Bash 启动训练。下方按迁移后的路径展示命令，原始日志保留当时的路径。完整脚本见 [train.sh](runs/2026-11-28-a100-smoke/train.sh)，内部执行以下命令。

~~~bash
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
export CUDA_VISIBLE_DEVICES=0 OMP_NUM_THREADS=4 PYTHONUNBUFFERED=1
.venv/bin/train Mjlab-Velocity-Flat-Backlash-OpenMD --env.scene.num-envs 64 --agent.max-iterations 5 --agent.seed 42 --agent.logger tensorboard --agent.run-name smoke_a100_64x5_s42
~~~

<a id="smoke-2"></a>

### 结果

16:39:53 至 16:42:25（UTC+8），含首次 Warp 编译及退出，共 152 秒。训练器记录五轮累计约 10 秒。每轮 64 × 24 = 1536 个环境步，共 7680 步。每秒采样的整张 GPU 显存使用量最高 819 MiB。所有记录的 TensorBoard 标量有限，每轮 nan_state 均为 0。两个 checkpoint 各检查了 76 个张量，均为有限值。仿真仍有跌倒，五轮用于验证训练流程。启动时有 tyro 参数类型提示、执行器表达式同时匹配三个 site 的提示及 Warp API 弃用提示，全文在 train.log。

|迭代|平均回报|价值损失|吞吐（环境步/秒）|
|---:|---:|---:|---:|
|0|-0.3693|0.03904|468|
|1|-0.3447|0.05642|877|
|2|-0.3607|0.03776|876|
|3|-0.3933|0.03076|876|
|4|-0.3341|0.02635|846|

最终 checkpoint 为 model_4.pt。训练器自动写出的 ONNX 已用 scripts/check_openmd_training.py --onnx 验证输入输出及数值探针。此轮未单独评估步态。原始运行目录位于训练仓库的 logs/rsl_rl/openmd_velocity/20261128-164010_smoke_a100_64x5_s42。归档时移除终端颜色码，对事件文件名中的主机名做了替换，并将 ONNX 文件命名为 policy.onnx。params/ 保存实际生效的环境与 PPO 参数，scalars.json 包含全量标量，packages.txt 保存包版本。

<a id="replay"></a>

## 五轮 PPO 的 ONNX 闭环回放

使用上级目录 policy.onnx（SHA-256 d337186258e01329e024cf87165269d4b71088b988b3baed0ff29c41e27a4551）和原训练提交的 OpenMD 带回差行走任务 play 配置。在同一 seed 42 仿真会话中连续 reset 三次，每步从当前 61 维观测计算 14 维动作，物理在 A100 上运行。前向指令 0.20 m/s，侧向、偏航、头和身体指令为零；关闭外加推扰。每次最多观察 4 秒，达到终止条件时保留最后姿态。三次均触发 fell_over，具体时间和沿初始朝向的基座位移见 results.json。位移包含前倾和跌倒。

服务器脚本位于训练仓库的同级目录 replay-smoke。以下命令在训练仓库运行。模拟输出包括实际 MuJoCo 编译模型 scene.mjb 与 50 Hz 的 qpos 序列。渲染器按记录的姿态绘帧。视频每次先原速再四分之一速，终止帧短暂停留。网页展示同一组轨迹，支持旋转视角、速度、暂停和选帧；网页将每次试验的初始水平位置移至原点，保留相对位移。

~~~bash
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
CUDA_VISIBLE_DEVICES=0 OMP_NUM_THREADS=4 MUJOCO_GL=egl .venv/bin/python -u ../replay-smoke/simulate.py
MUJOCO_GL=egl .venv/bin/python ../replay-smoke/render.py
nohup .venv/bin/python -u ../replay-smoke/viewer.py > ../replay-smoke/viewer.log 2>&1 </dev/null &
~~~

服务监听服务器 127.0.0.1:18759。本机通过 SSH 将 127.0.0.1:18759 转发到服务器同一端口。视频为 960 × 576、25 fps、590 帧。归档的 episode-*.npy 保存各次仿真的姿态。

[闭环仿真代码](runs/2026-11-28-a100-smoke/replay/simulate.py) · [视频渲染代码](runs/2026-11-28-a100-smoke/replay/render.py) · [逐次结果](runs/2026-11-28-a100-smoke/replay/results.json)

<a id="gallery"></a>

## OpenMicroDuck 权重回放服务

训练项目使用 JoyandAI/microduck_rl 的 openmd-training 分支。训练入口、HD-1910 m6 模型、任务、奖励和 PPO 配方来自该分支及其依赖。本目录负责权重发现、固定指令仿真和三维展示。

JoyandAI 官方行走参考权重来自 [OpenMicroDuck 固定版本](https://github.com/JoyandAI/OpenMicroDuck/tree/b68c608e65d55a064b5d9e27f97d84e905862bdc/policies)，SHA-256 已与官方 settings JSON 核对。

网页的“训练权重”选择一次已保存的 ONNX，“试验”选择这套权重的一条轨迹。取消循环播放后可逐控制步查看。三个试验与最早的 5 轮回放一致，每次最多 4 秒，前进指令 0.20 m/s，侧向、偏航、头身指令固定为零。模型若触发跌倒判据，最后一帧保留终止姿态。4 秒内的机身位移包含倾倒产生的位移。每个 checkpoint 的结果只覆盖这个测试条件。

<a id="gallery-1"></a>

### 目录和自动发现

服务器的 /home/students/user/myf/OpenMicroDuck-Lab/gallery 存放本目录的 Python 程序。训练环境在同级 microduck_rl，原始回放模型在 replay-smoke/scene.mjb。import_policies.py 检查训练器自动输出的 logs/rsl_rl/openmd_velocity/<run>/*.onnx、对应 model_<i>.pt 及 params/env.yaml，只处理 OpenMD 带回差的行走场景。训练器会覆盖同一 run 的 ONNX 文件；扫描捕获到的稳定版本会连同 SHA-256、轮数和原始文件在 catalog 中独立留存。已被覆盖且未曾被扫描到的中间版本，可以从其 PT 用上游导出脚本另行导出。网页展示轮数为 checkpoint 编号加一。

扫描任务在上次任务结束后约 30 秒执行，使用物理 GPU 1 做闭环仿真。发布完成后网页约 5 秒内更新候选项。发布采用临时目录加原子重命名，前端只读取已完成的目录。相机可自由旋转，播放读取预先记录的 qpos。

<a id="gallery-2"></a>

### 服务与恢复

服务端用户级 systemd 管理 openmd-gallery.service（端口 18760）、openmd-policy-import.timer 和 openmd-gallery-health.timer。linger 使服务可在该用户退出后运行，并随服务器启动。网页进程异常退出后约 4 秒重启；健康检查每分钟检测 HTTP，两次失败后重启服务。服务器网络或供电中断期间页面不可用。Mac 用户级 launchd 管理 lab.openmd.gallery-forward，恢复通往 127.0.0.1:18760 的 SSH 转发。登录 Mac 并连接实验室网络后，可打开 http://127.0.0.1:18760/ 。专用转发密钥和主机配置仅在设备上保存。

~~~bash
systemctl --user status openmd-gallery.service
systemctl --user list-timers 'openmd-*'
journalctl --user -u openmd-policy-import -n 40
~~~

新一批八种平地动作的分阶段录像在网页“八个动作 · 分阶段仿真录像”中单独选择。可选节点为 100、1000 和 10000 次 PPO 更新。训练器写出 ONNX 后，录像队列在对应的任务环境中回放并发布 MP4，网页每五秒刷新一次列表。[启动命令和评估条件](#skills)

[权重导入](services/policy-gallery/import_policies.py) · [行走评估](services/policy-gallery/evaluate.py) · [网页服务](services/policy-gallery/openmd-gallery.service) · [健康检查](services/policy-gallery/check-health.sh)

## 历史记录与交接资料

以下按原记录保留资源预检、硬件排障、早期训练计划及交接模板。复现本批训练请使用上方[八动作训练命令](#skills)。

<a id="preflight"></a>

## OpenMD PPO 冒烟测试资源检查 · 2026-11-28

状态为资源检查完成，训练未启动。服务器时间 16:29:27 至 16:29:49。SSH 默认通道在握手阶段超时，使用本机已有的同一目标备用路由成功登录。未修改 SSH 配置。

<a id="preflight-1"></a>

### 实际执行的资源检查

在服务器执行以下两组只读命令。第一组返回 0。第二组返回 0（末条 free 的退出状态），其中 squeue 和 uv 均未在非交互 shell 的 PATH 中返回路径。

~~~bash
nvidia-smi; uname -m; df -h ~ /data
~~~

~~~bash
for i in 1 2 3 4 5 6; do date +%T; nvidia-smi --query-gpu=index,utilization.gpu,memory.free,temperature.gpu --format=csv,noheader,nounits; sleep 2; done; ls -ld /data/"$(id -un)"; command -v squeue; command -v uv; df -h /tmp /dev/shm; free -h
~~~

架构 x86_64，驱动 570.124.06，nvidia-smi 显示 CUDA 12.8。每卡总显存 49140 MiB。16:29:27 的进程和显存快照如下。

|GPU|活动计算进程（PID / 显存 MiB）|总占用 MiB|利用率|
|---|---|---:|---:|
|0|VLLM::Worker_TP0 2306189 / 23686，Python 2367984 / 7870|31573|0%|
|1|VLLM::Worker_TP1 2306190 / 23686，Python 2367985 / 8266|31969|100%|
|2|Python 2150774 / 27988|28003|12%|
|3|Python 2151926 / 28088|28101|82%|

连续采样，每格依次为利用率（%）、空闲显存（MiB）、温度（°C）。

|时间|GPU 0|GPU 1|GPU 2|GPU 3|
|---|---|---|---|---|
|16:29:36|100 / 16978 / 78|100 / 16582 / 85|41 / 20548 / 86|5 / 20450 / 74|
|16:29:38|0 / 16978 / 75|0 / 16582 / 83|70 / 20548 / 86|0 / 20450 / 74|
|16:29:40|0 / 16978 / 74|100 / 16582 / 85|100 / 20548 / 87|12 / 20450 / 75|
|16:29:43|100 / 16978 / 77|100 / 16582 / 85|18 / 20548 / 84|100 / 20450 / 79|
|16:29:45|0 / 16978 / 75|100 / 16582 / 87|3 / 20548 / 85|45 / 20450 / 78|
|16:29:47|0 / 16978 / 74|100 / 16582 / 86|63 / 20548 / 86|3 / 20450 / 76|

家目录和 /tmp 位于根分区，总量 916G，已用 861G，可用 9.2G，使用率 99%。/data 总量 13T，已用 12T，可用 203G，使用率 99%。/dev/shm 可用 63G。物理内存 125 GiB，可用 73 GiB。交换空间 9.0 GiB，已用 7.2 GiB。

<a id="preflight-2"></a>

### 执行决定与待运行命令

四张卡均有活跃计算任务，每张在采样中都达到过 100% 利用率。本次按共享服务器现有负载暂缓安装与训练。实际执行的训练命令为零条，实际 PPO 更新为零次。没有训练退出码、显存峰值、损失、checkpoint 或 TensorBoard 事件文件。

以下仅为下次获得资源后，在训练仓库中激活独立环境后运行的命令。训练前重新检查资源并绑定获分配 GPU。核对参数使用的上游 openmd-training 提交为 c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77。

~~~bash
train Mjlab-Velocity-Flat-Backlash-OpenMD \
  --env.scene.num-envs 64 \
  --agent.max-iterations 5 \
  --agent.seed 42 \
  --agent.logger tensorboard \
  --agent.run-name "smoke_m6_$(date +%Y%m%d_%H%M%S)"
~~~

<a id="archive-01"></a>

## 01 · Radxa ZERO 3W: Debian, networking & SSH

This field guide assumes a Radxa ZERO 3W booted into Debian Bookworm, with keyboard/HDMI initially available. The macOS laptop is the **SSH client**, not the runtime machine.

<a id="archive-01-1"></a>

### Boot and network

1. Flash the correct board-compatible system image to a microSD using balenaEtcher (confirm the target disk first). Avoid overwriting existing media until it is backed up.
2. Power Radxa from a correct **5 V** supply, according to the board power documentation. HDMI output alone does not prove a successful or unsuccessful boot; some images are headless.
3. From a local Debian terminal on the board, bring up Wi-Fi. If `nmtui` is installed, `sudo nmtui` → **Activate a connection**. Use the *same LAN* as the Mac. Otherwise check `nmcli`, `ip a` and the router's DHCP clients.
4. On Radxa, discover address and login name:

~~~bash
whoami
hostname -I
ip -brief address
~~~

5. Install/enable SSH **on Radxa** if needed:

~~~bash
sudo apt update
sudo apt install -y openssh-server
sudo systemctl enable --now ssh
systemctl status ssh --no-pager -l
~~~

6. On the Mac, connect with the actual values (example IP is **not** the saved device address):

~~~bash
ssh radxa@<RADXA_IP>
~~~

On first login verify the host fingerprint before accepting it, and use your Debian password. There is **no** need to install servo SDKs on macOS.

<a id="archive-01-2"></a>

### SSH troubleshooting

If SSH says `Connection closed by <IP> port 22`, the remote end accepted transport then closed it; do not assume Wi-Fi failure. On Radxa check:

~~~bash
hostname -I
whoami
sudo systemctl status ssh --no-pager -l
sudo journalctl -u ssh -b -n 40 --no-pager
sudo ss -lntp | grep ':22'
~~~

On Mac:

~~~bash
ssh -vvv <USERNAME>@<RADXA_IP>
~~~

If the command `ssh` is absent on Debian, install `openssh-server`. If `sshd -t` reports errors, fix those before restarting the service. Do not expose the board's SSH port to the public internet for this experiment.

<a id="archive-01-3"></a>

### Distinguish machines

- `(base) ...@Mac ... %` is a command run on the Mac.
- `radxa@radxa-zero3:~$` is a shell **on the Radxa**.
- `python3-serial`, `/dev/ttyS2` and `robotctl` diagnostics run **on Radxa**.
- GPU PPO training is a third environment, an independent Linux NVIDIA server; **do not train on the physical robot**.

<a id="archive-01-4"></a>

### References

- [Radxa ZERO 3 documentation](https://docs.radxa.com/zero/zero3)
- [OpenMicroDuck](https://github.com/JoyandAI/OpenMicroDuck)

<a id="archive-02"></a>

## 02 · Zero Robot HAT, UART2 and power safety

<a id="archive-02-1"></a>

### Physical chain

```text
Mac (SSH terminal)       Linux/NVIDIA server (offline training, unrelated to servo bus)
     | Wi-Fi
Radxa ZERO 3W (Debian)
     | UART2_M0, /dev/ttyS2 through 40-pin header
Zero Robot HAT (half-duplex TTL bus transceiver)
     | servo TTL data + verified servo power rail
HD-1910-C001 bus servos (15 joints) + probable IMU-to-servo bridge ID 200
```

The board's own USB-C supply and the **servo rail** are not interchangeable. In our test, SSH and `/dev/ttyS2` worked with no servo-bus replies until the HAT servo bus was separately powered.

<a id="archive-02-2"></a>

### Electrical precautions

- OpenMicroDuck reference BOM lists a **7.4 V nominal, 2S lithium-ion pack**, **8.4 V fully charged**. This is *not* a recommendation to plug it into any fitting 2-pin socket.
- Identify your **exact HAT PCB revision**, battery-input terminal, marked voltage and polarity, harness pinout and protection circuitry before connecting power. Confirm with a multimeter if qualified.
- **Never apply 7.4 V/8.4 V to Radxa USB-C or the 5 V GPIO rails.** The battery needs the designated HAT/bridge power input only.
- Power off and unplug sources before changing HAT seating, servo connectors, battery wiring or adding a voltmeter in resistance/continuity mode.
- Check for current rating, no pin reversal, no damaged cells, no short circuits, normal temperature. Use a compatible protected pack and proper charger. If unsure, get a competent lab supervisor to check it.
- A broken 3D-printed shell requires avoiding motor activation, `robotctl robot init`, movement commands and policy deployment regardless of successful ping.

<a id="archive-02-3"></a>

### UART2: software validation only

```bash
ls -l /dev/ttyS2
sudo fuser -v /dev/ttyS2 2>/dev/null
sudo dmesg | grep -Ei 'ttyS2|fiq|uart2' | tail -n 40
grep -A 12 '^\[bus\]' /etc/robot/robotd.toml
```

Observed from the actual machine:

```text
fe660000.serial: ttyS2 at MMIO 0xfe660000 ... base_baud = 1500000 ... 16550A
[platform] variant = "open_microduck"
[bus] port = "/dev/ttyS2", driver = "hd1910"
```

`base_baud` is driver metadata; the validated field test sets **1,000,000 bps** explicitly. Likewise, `Registered FIQ tty driver` alone **does not demonstrate** a conflict. The existence of the `ttyS2` character device does not in isolation prove correct pinmux, HAT circuitry or physical servo power. The successful Ping replies are stronger end-to-end evidence.

The UART2_M0 pin functions are commonly mapped to 40-pin **Pin 8 (TX)** and **Pin 10 (RX)**, with board ground (e.g. Pin 6). Do not connect a single-wire servo bus directly to these CMOS UART signals: the HAT is responsible for the half-duplex electrical interface. Verify your HAT and overlay using board docs; do not alter the bootloader simply because the ping returned zero.

<a id="archive-02-4"></a>

### References

- [Radxa ZERO 3 docs](https://docs.radxa.com/zero/zero3)
- [OpenMicroDuck hardware BOM](https://github.com/JoyandAI/OpenMicroDuck/blob/main/docs/bom.md)
- [OpenMicroDuck servo notes](https://github.com/JoyandAI/OpenMicroDuck/blob/main/docs/servo.md)

<a id="archive-03"></a>

## 03 · HD1910 / FT-HLS: read-only servo ID discovery

<a id="archive-03-1"></a>

### Prerequisites

- Radxa ZERO 3W Debian and SSH working.
- Zero Robot HAT seated on the correct 40-pin header.
- Servo bus has **independent power** via the intended HAT power input; verify polarity, wiring, and battery limits before switching it on. Radxa USB-C alone does not establish servo-bus power.
- `/dev/ttyS2` maps to the HAT UART2 path, has the correct pinmux, and is not owned by `robotd`, a serial console, or another application.
- Confirm `/etc/robot/robotd.toml` says `variant = "open_microduck"` and `driver = "hd1910"`. This script is **not** for original XL330 Dynamixel 2.0 devices.
- Hardware shell is damaged: read-only Ping only. Do not enable torque, set position, change IDs or run robot init.

<a id="archive-03-2"></a>

### 1. Verify the serial path and config (non-mutating)

~~~bash
ls -l /dev/ttyS* /dev/ttyUSB* /dev/ttyACM* 2>/dev/null
sudo fuser -v /dev/ttyS2 2>/dev/null
sudo dmesg | grep -Ei 'fiq|ttyS2|uart2' | tail -n 40
grep -A 12 '^\[bus\]' /etc/robot/robotd.toml
~~~

Note: `Registered FIQ tty driver` by itself does not prove a UART2 conflict. `base_baud = 1500000` in dmesg is driver metadata; the scan explicitly uses 1,000,000 bps.

<a id="archive-03-3"></a>

### 2. Install only the needed serial Python package (on Radxa, not Mac)

~~~bash
sudo apt update
sudo apt install -y python3-serial
/usr/bin/python3 -c "import serial; print(serial.__version__)"
~~~

Field session used Debian Bookworm package `python3-serial 3.5-1.1` and printed `3.5`. Installation on Mac is unnecessary; Mac is only the SSH client.

<a id="archive-03-4"></a>

### 3. Execute the scan (non-motion, writes only the PING instruction to the UART)

Copy `scripts/scan_hd1910.py` to `~/scan_hd1910.py` on the Radxa (e.g. scp from your Mac), then:

~~~bash
sudo /usr/bin/python3 ~/scan_hd1910.py
~~~

The program sends a **single-target Ping instruction** across IDs 0–253 at 1 Mbps, checks checksum and response ID, and prints responding IDs. It does not write position, torque, EEPROM or other control registers. A response alone does not guarantee a physically healthy joint.

<a id="archive-03-5"></a>

### 4. Verified field output (2026-11-28)

~~~text
Scanning /dev/ttyS2 at 1000000 bps
Found servo ID: 10
Found servo ID: 11
Found servo ID: 12
Found servo ID: 13
Found servo ID: 14
Found servo ID: 20
Found servo ID: 21
Found servo ID: 22
Found servo ID: 23
Found servo ID: 24
Found servo ID: 30
Found servo ID: 31
Found servo ID: 32
Found servo ID: 33
Found servo ID: 34
Found servo ID: 200
Detected IDs: [10, 11, 12, 13, 14, 20, 21, 22, 23, 24, 30, 31, 32, 33, 34, 200]
Total: 16
~~~

Per upstream [OpenMicroDuck joint map](https://github.com/JoyandAI/OpenMicroDuck/blob/main/docs/README.md):

| Device ID | Expected joint group |
|---|---|
| 10/11/12/13/14 | Right hip yaw / hip roll / hip pitch / knee / ankle |
| 20/21/22/23/24 | Left hip yaw / hip roll / hip pitch / knee / ankle |
| 30/31/32/33/34 | Neck pitch / head pitch / head yaw / head roll / mouth |
| 200 | Likely IMU-to-servo bridge (responding on bus, not a 16th motion joint) |

Duplicate IDs cannot be distinguished reliably by a shared-bus scan. Verify any discrepancies with each device isolated, powered down before rearranging connections.

<a id="archive-03-6"></a>

### 5. When nothing replies

`Detected IDs: []` means **no validated response**, not “all servos are dead”. Check HAT servo power first (this was the real issue in the field session), then connector orientation, half-duplex translator, UART2 pinmux, device ownership, protocol/baud and physical cable continuity. Never brute-force write register values to “test”.

<a id="archive-04"></a>

## 04 · Why robotctl works but robotd health is unavailable

<a id="archive-04-1"></a>

### Observed software and state

The machine had `/usr/local/bin/robotctl` resolving to a binary under `/opt/robot/daemon/releases/0.13.3-stable-gate/bin/robotctl`; `robotctl version` printed `robotctl 0.13.2 rev unknown`. **The release path and printed binary version differ**; investigate before trying to deploy policies.

`/opt/robot/daemon/current/bin/` contained `robotctl`, `robotd`, `configd`, `updaterd` and other daemons, but `systemctl status robotd` returned `Unit robotd.service could not be found`. `systemctl list-unit-files --all | grep ...` returned no matching service entries, `journalctl -u robotd` returned no entries, and `robotctl health` showed missing sockets:

- `/run/robotd.sock`
- `/run/configd.sock`
- `/run/updaterd.sock`

**Interpretation:** the binaries exist, but the service units were not registered/installed and no daemons were listening at the expected sockets. This is not a missing Python servo library and not proof of hardware failure.

<a id="archive-04-2"></a>

### Read-only inspection commands

~~~bash
robotctl --help
robotctl version
robotctl health
readlink -f /usr/local/bin/robotctl
ls -lah /opt/robot/daemon/current/bin/
find /opt/robot/daemon/current -type f \( -name 'robotd.service' -o -name 'configd.service' -o -name 'updaterd.service' \) -print
systemctl list-unit-files --all | grep -Ei 'robotd|configd|updaterd' || true
systemctl status robotd --no-pager -l
sudo journalctl -u robotd -b -n 40 --no-pager
ls -lah /etc/robot
grep -A 15 '^\[bus\]' /etc/robot/robotd.toml
~~~

<a id="archive-04-3"></a>

### No blind service installation

Do **not** invent a minimal `robotd.service` or use a random `ExecStart` taken from unrelated hardware. The official deployment lifecycle can include environment variables, dependent services, updater logic, runtime libraries, policy paths, udev and hardware initialization. Restoring a unit requires comparing the installed release with the **matching upstream revision** and installation scripts.

Do not run `sudo systemctl start robotd`, `robotctl robot init`, `robotctl robot relax`, policy load or any motion commands until the broken shell is repaired and the mechanism mechanically supported. Start/initialization may touch firmware, torque and joint targets even if the intention is only “health.”

If the goal is **only** to establish bus presence, use the isolated read-only Ping script while `robotd` is stopped; it successfully confirmed 16 replies during this field test.

<a id="archive-04-4"></a>

### After physical repair: acceptance gates

1. Verify safe mechanics, power, polarity, joint orientation, free range and absence of obstructions.
2. Restore **version-matched** daemon services according to project scripts.
3. Confirm all 15 joints and ID 200, battery telemetry, IMU orientation and per-joint positions; compare to the physical assembly.
4. Verify policy ONNX shape, model provenance, action scaling and HOME joint order; only then attempt supported actuator enable and progressively bounded movement.
5. Keep an accessible emergency stop / power disconnect and a mechanical stand that cannot drop the robot when torque changes.

Official context: [runtime architecture](https://github.com/pollen-robotics/microduck/blob/main/docs/design/robotd-design.md), [OpenMicroDuck architecture](https://github.com/JoyandAI/OpenMicroDuck/blob/main/docs/architecture.md).

<a id="archive-05"></a>

## 05 · Offline OpenMD reinforcement learning: lab GPU playbook

**Historical plan.** This playbook predates the lab runs. See the [completed smoke test](#smoke) and the [300-iteration experiment](#walk300) for the commands and measured results. No motion commands need to be sent to the damaged physical robot.

<a id="archive-05-1"></a>

### Repositories and the correct task

- [JoyandAI/OpenMicroDuck](https://github.com/JoyandAI/OpenMicroDuck): robot design, six ONNX policies, CPU-only Motion Lab. Motion Lab **replays policies**, it is **not** PPO training.
- [JoyandAI/microduck_rl](https://github.com/JoyandAI/microduck_rl): MJLab + MuJoCo Warp + PPO training.
- Use the dedicated HD1910 robot / BAM m6 task `Mjlab-Velocity-Flat-Backlash-OpenMD` rather than `...MicroDuck` (original XL330).
- Training uses an NVIDIA GPU, normally on Ubuntu x86_64. A macOS laptop can run CPU-only Motion Lab; Radxa is intended for later 50 Hz inference, not large-scale PPO training.
- OpenMD observation/actions: **[1,61] → [1,14]**, with 14 actuated motion joints (mouth not part of network output); separate ID 200 is the likely IMU bridge.

Upstream docs:
- [OpenMicroDuck PPO 训练教程](https://github.com/JoyandAI/microduck_rl/blob/openmd-training/docs/OpenMicroDuck_PPO%E8%AE%AD%E7%BB%83%E6%95%99%E7%A8%8B.md)
- [AutoDL setup and StandUp retraining](https://github.com/JoyandAI/microduck_rl/blob/openmd-training/docs/autodl_standup_retrain_guide.md)
- [Task index](https://github.com/JoyandAI/microduck_rl/blob/develop/docs/OpenMicroDuck_retrain_guide.md)

<a id="archive-05-2"></a>

### Phase A — GPU and storage inventory (no installs yet)

Run **on the lab GPU server, not on Radxa**:

~~~bash
uname -m
nvidia-smi
df -h /home/students/user/myf/OpenMicroDuck-Lab
python3 --version
which python3 git
~~~

Confirm lab policy / other users' GPU load. Use a writable project directory with sufficient storage for CUDA wheels and checkpoints; avoid arbitrary `sudo apt upgrade` on shared servers. Never publish SSH passwords, keys, private IPs, hostnames, environment secrets or W&B tokens.

<a id="archive-05-3"></a>

### Phase B — fetch the exact OpenMD training branch

The migrated lab checkout is ready. Clone the training repository only for a fresh installation.

~~~bash
mkdir -p /home/students/user/myf/OpenMicroDuck-Lab
cd /home/students/user/myf/OpenMicroDuck-Lab
if [ ! -d microduck_rl ]; then
  git clone --single-branch --branch openmd-training https://github.com/JoyandAI/microduck_rl.git
fi
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
git status --short
git rev-parse --short HEAD
ls scripts/check_openmd_training.py src/mjlab_microduck/tasks/openmd_env_cfg.py vendor/bam/bam/params/hd1910/m6.json
~~~

Pin the actual commit SHA in your run notes. In a shared lab, use the correct conda/module CUDA environment and do not interfere with running jobs.

<a id="archive-05-4"></a>

### Phase C — install and verify training dependencies

~~~bash
# Install uv only if not already present.
command -v uv || (curl -LsSf https://astral.sh/uv/install.sh | sh)
export PATH="$HOME/.local/bin:$PATH"
uv python install 3.12
export UV_HTTP_TIMEOUT=600
bash scripts/autodl_setup.sh --task Mjlab-Velocity-Flat-Backlash-OpenMD
uv pip install --python .venv/bin/python --no-deps -e .
source .venv/bin/activate
uv pip check --python .venv/bin/python
python - <<'PY'
import torch
print("Torch:", torch.__version__, "CUDA:", torch.version.cuda)
assert torch.cuda.is_available(), "CUDA is not available; inspect driver/torch build"
print("GPU:", torch.cuda.get_device_name(0))
print("CUDA tensor:", torch.ones(1, device="cuda").item())
PY
python scripts/check_openmd_training.py
~~~

Look for `HD-1910 m6 OK` and correct OpenMD task registration. The upstream install script derives package constraints from `uv.lock`; avoid substituting unrelated versions by hand.

<a id="archive-05-5"></a>

### Phase D — smoke-test PPO before a long run

~~~bash
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
TASK=Mjlab-Velocity-Flat-Backlash-OpenMD
TAG=$(date +%Y%m%d_%H%M%S)
.venv/bin/train "$TASK" --env.scene.num-envs 64 --agent.max-iterations 5 \
  --agent.seed 42 --agent.logger tensorboard --agent.run-name "smoke_m6_$TAG"
~~~

Pass if five updates complete, losses/rewards are finite, no `nan_state` episodes, logs/checkpoint are generated, and the virtual robot assets load correctly. This is **not yet a trained walking gait**.

<a id="archive-05-6"></a>

### Phase E — full baseline training on approved GPU resources

Upstream illustrative budget (tune after monitoring actual VRAM and throughput):

~~~bash
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
TASK=Mjlab-Velocity-Flat-Backlash-OpenMD
TAG=$(date +%Y%m%d_%H%M%S)
.venv/bin/train "$TASK" --env.scene.num-envs 4096 --agent.max-iterations 10000 \
  --agent.seed 42 --agent.save-interval 250 \
  --agent.logger tensorboard --agent.run-name "walk_m6_$TAG"
~~~

On shared GPUs, first test lower concurrency (e.g. 512/1024 envs) and arrange exclusive or scheduled GPU usage. **VRAM free does not mean compute free**. Log git commit, task ID, seeds, environment count, curriculum, BAM m6 checksum, GPU, driver and dependency versions.

<a id="archive-05-7"></a>

### Phase F — eval, checkpoint selection and export

Locate your run and checkpoint (adjust path to actual experiment directory):

~~~bash
find logs/rsl_rl/openmd_velocity -type f -name 'model_*.pt' | sort -V | tail -10
~~~

After setting `PT=/absolute/path/to/model_xxxx.pt`:

~~~bash
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
TASK=Mjlab-Velocity-Flat-Backlash-OpenMD
PT=/absolute/path/to/model_xxxx.pt  # replace with YOUR checkpoint
play "$TASK" --checkpoint-file "$PT" --num-envs 1 --viewer viser
mkdir -p exports
python scripts/export.py "$TASK" --checkpoint-file "$PT" --num-envs 1 --onnx-file exports/openmd_walk_candidate.onnx
python scripts/check_openmd_training.py --onnx exports/openmd_walk_candidate.onnx
~~~

Export through the provided `scripts/export.py` so observation normalization is baked into ONNX. Validate 61D input/14D output, finite action values, and file SHA-256. Track multiple seeds; measure falling, stable walking, command-tracking error, slip, joint limits and cross-randomization robustness. Do not choose by reward alone. No real-hardware tests until the damaged shell is fixed and safety gates in [runtime diagnostics](#archive-04) are cleared.

<a id="archive-05-8"></a>

### Phase G — CPU Motion Lab preview (no new training)

On your Mac (or compatible Linux desktop), independently:

~~~bash
git clone https://github.com/JoyandAI/OpenMicroDuck.git
cd OpenMicroDuck/motion-lab
./setup.sh
./run.sh
~~~

The local browser visits `http://127.0.0.1:18765`. This runs pre-trained ONNX in CPU MuJoCo, not GPU PPO. It offers visual sanity checks of standing/walking etc. For evaluation of a newly trained `.pt`, prefer the matching mjlab task first; Motion Lab has its own modeling assumptions.

<a id="archive-05-9"></a>

### Exit criteria

- [ ] Environment: NVIDIA + CUDA + HD1910 m6 preflight good.
- [ ] 64×5 smoke training completes with valid checkpoint and no NaN.
- [ ] Baseline training runs at an approved GPU budget with saved reproducibility metadata.
- [ ] More than one checkpoint/seed evaluated on consistent physical settings.
- [ ] ONNX exported with normalizer and shape verified.
- [ ] New policy **not** deployed to damaged hardware.

<a id="archive-06"></a>

## 06 · Troubleshooting matrix & observed session

<a id="archive-06-1"></a>

### Actual session — 2026-11-28

**Board:** Radxa ZERO 3W, Debian Bookworm, Zero Robot HAT, FT-HLS HD1910 servos.

**Observed:** `/dev/ttyS1` and `/dev/ttyS2` were present; no `ttyUSB` / `ttyACM` device; `fuser /dev/ttyS2` empty. Kernel printed `fe660000.serial: ttyS2 ... 16550A`. Robot configuration: `variant = "open_microduck"`, `driver = "hd1910"`, `port = "/dev/ttyS2"`.

Before HAT servo power, a full read-only Ping scan at 1 Mbps returned `Detected IDs: []` / `Total: 0`; sample ID 1/10/11/20/30 all read `RX: EMPTY`. After powering the HAT using the correct 7.4 V battery configuration, unchanged scan returned IDs 10–14, 20–24, 30–34, 200 (16 responses).

**Result interpretation:** Powering the servo rail resolved the observed “zero responses” case. Servo motion, torque safety, IMU data quality, policy inference and training remain unverified.

<a id="archive-06-2"></a>

### Symptoms and next checks

| Symptom | Likely areas | Safe first action |
|---|---|---|
| HDMI no signal | Input/cable, OS image lacks desktop, boot failure | Check network / SSH; use 3.3 V UART for boot logs if necessary |
| SSH “Connection closed by ... port 22” | Service/config/remote end closes session | On Radxa check `systemctl status ssh`, `journalctl -u ssh`, then Mac `ssh -vvv` |
| `/dev/ttyS2` missing | Device tree / kernel overlay | Inspect `dmesg` and board image; do not short pins |
| `ttyS2` exists but Ping `Total: 0` | Servo power, HAT/half-duplex, pinmux, cable, protocol/baud | **Check servo power first**, then UART wiring and ownership |
| `Registered FIQ tty driver` | Kernel registered FIQ driver | Do not infer UART is occupied without more evidence |
| `robotctl health` cannot reach sockets | Missing/stopped robot services | Inspect installed binaries, systemd units and config read-only |
| 16 Ping replies but no motion | Ping is not actuation/IMU test | Do not attempt motion with broken shell |
| PPO OpenMD task not listed | Wrong Git branch, missing editable installation | Verify `python scripts/check_openmd_training.py` and task ID |
| CUDA OOM in training | Too many concurrent envs or shared GPU load | Reduce env count; obey lab sharing policy |

<a id="archive-06-3"></a>

### Read-only diagnostics bundle (safe with broken shell)

~~~bash
whoami
hostname -I
ls -l /dev/ttyS* 2>/dev/null
sudo fuser -v /dev/ttyS2 2>/dev/null
sudo dmesg | grep -Ei 'ttyS2|fiq|uart2' | tail -n 30
robotctl --help
robotctl version
robotctl health
systemctl status robotd --no-pager -l
ls -lah /opt/robot/daemon/current/bin/
grep -A 12 '^\[bus\]' /etc/robot/robotd.toml
~~~

Keep real IP addresses, passwords and SSH keys out of shared issue reports.

<a id="handover"></a>

## OpenMicroDuck Bring-up & Offline RL — reusable coding-agent prompt

> Copy the following prompt into Codex, Claude Code, or another repo-aware coding assistant. Use the field notebook in this folder as observed evidence, not as an excuse to operate damaged hardware.

<a id="handover-1"></a>

### Prompt

You are a senior robotics engineer, embedded Linux developer and reinforcement learning researcher. Help me reproduce and extend **JoyandAI/OpenMicroDuck** (HD1910 / Zero Robot HAT / Radxa ZERO 3W) and its **JoyandAI/microduck_rl** training repo.

<a id="handover-2"></a>

#### Known facts (verified in a real session)

- Debian Bookworm on Radxa ZERO 3W, accessible through SSH from Mac.
- `/dev/ttyS2` exists; `/etc/robot/robotd.toml` has `variant = "open_microduck"`, `driver = "hd1910"`, `port = "/dev/ttyS2"`.
- `robotctl` and `robotd` binaries exist under `/opt/robot/daemon`, but systemd `robotd.service` was not registered; `robotctl health` could not reach runtime sockets.
- A validated 1 Mbps FT-HLS read-only Ping discovered 10–14, 20–24, 30–34, and 200 **after** supplying separate 7.4 V 2S servo power. With no servo-rail power, discovery was empty.
- Mechanical housing is BROKEN. No movement, torque enabling, `robot init`, `robot relax`, servo register writes or physical policy tests are authorized.
- A Mac is for SSH and desktop playback. A separate lab NVIDIA GPU Linux machine will be used for PPO training; its specs and workload have not yet been collected.

<a id="handover-3"></a>

#### Mission

Deliver a reproducible **offline-only sim training workflow** for HD1910 using the upstream OpenMD fork, preserving evidence and avoiding any claim of tests that were not actually run.

<a id="handover-4"></a>

#### Plan and outputs

1. **Repo and environment audit**: inspect the latest upstream branches, docs, `pyproject.toml`, `uv.lock`, `scripts/autodl_setup.sh` and registered OpenMD tasks. Record actual commit hashes and command availability; never assume the original `MicroDuck` task is appropriate for OpenMD.
2. **Lab GPU preflight**: collect `uname -m`, `nvidia-smi`, free storage/quota, CUDA driver/PyTorch compatibility, GPU contention and available writable paths. Never use shared GPUs without following allocation rules. Do not request SSH secrets.
3. **Training environment**: clone `JoyandAI/microduck_rl` at the verified `openmd-training` branch (or a newer explicitly validated equivalent), install Python 3.12 + pinned uv dependencies, run `check_openmd_training.py`, check HD1910 BAM m6 calibration and task registration.
4. **Smoke experiment**: run `Mjlab-Velocity-Flat-Backlash-OpenMD` with 64 virtual envs, 5 PPO updates, seed 42. Collect stdout, tracebacks, environment versions and metrics. Pass only if all steps and a checkpoint complete.
5. **PPO baseline**: choose parallel env count after VRAM/load measurements, compare against the matching upstream baseline with `nvidia-smi` monitoring, TensorBoard logs, exact configs and source SHA. Use a known resource budget; do not start an unbounded run.
6. **Evaluation**: fixed seeds and commands; measure NaN, fall/survival, command tracking, slip, joint limits, robustness across domains and realistic motion in rendered replay. Compare multiple checkpoints and include negative results.
7. **Export and validate**: only via upstream `scripts/export.py` (normalizer baked into ONNX). Verify `[1,61] → [1,14]`, all finite outputs, SHA-256 and provenance. Do not auto-deploy.
8. **Documentation and Git workflow**: write precise steps, exact commands and outputs into `OpenMicroDuck/docs`; add scripts with read-only defaults and tests. Prefer a feature branch and a reviewable PR. Never modify unrelated repos, never commit secrets or publish host addresses.

<a id="handover-5"></a>

#### Behavior requirements

- Distinguish `VERIFIED`, `PLANNED`, `BLOCKED`, and `FAILED` at every major milestone.
- Read tool/library help before issuing potentially destructive commands. Never assume `robotctl policy` exists in installed robotctl 0.13.2 just because another branch documents it.
- Do not substitute original XL330/Dynamixel 2.0 with HD1910/FT-HLS.
- All physical-robot commands remain read-only while the housing is broken. Do not modify bootloader, systemd unit files, GPIO pinmux or motor parameters automatically.
- Provide a rollback for any future authorized configuration write.
- If a dependency fails, isolate first failing package/command and present a targeted fix instead of broad system upgrades.
- Be explicit that Motion Lab is a **CPU replay** UI, not PPO trainer.
- Do not claim success until output, file, model metadata or benchmark evidence exists.

<a id="handover-6"></a>

#### Expected acceptance report

Deliver: environment matrix, versioned install guide, full smoke-training log, baseline experiment definition, learning-curve summary, evaluation table with mean/std across seeds, validated ONNX export, and clearly identified deferred hardware tasks. A complete plan without a real GPU run is **planning only**, not experiment success.

<a id="handover-7"></a>

### Upstream references

- [OpenMicroDuck](https://github.com/JoyandAI/OpenMicroDuck)
- [OpenMicroDuck / policies](https://github.com/JoyandAI/OpenMicroDuck/tree/main/policies)
- [OpenMicroDuck Motion Lab](https://github.com/JoyandAI/OpenMicroDuck/tree/main/motion-lab)
- [microduck_rl / openmd-training](https://github.com/JoyandAI/microduck_rl/tree/openmd-training)
- [Chinese PPO training tutorial](https://github.com/JoyandAI/microduck_rl/blob/openmd-training/docs/OpenMicroDuck_PPO%E8%AE%AD%E7%BB%83%E6%95%99%E7%A8%8B.md)
