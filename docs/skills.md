[← 04　第一次训练与导出](training.md)　·　[课程目录](../README.md)

# 05　把训练扩展到八个任务

进阶实验，需要上一课的环境和支持用户服务的 systemd。完整队列需要较长时间。只想检查结果可以直接看[评估方法](#skills-3)。

<a id="skills"></a>

## 先弄清任务之间的依赖

本批次使用 JoyandAI 的 `openmd-training` 分支，提交为 `c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77`。每个动作单独训练一套策略。训练队列包含起身、坐站、带传动间隙的行走、地面拾取、右脚踢球、左脚踢球、前滚翻，以及带传动间隙的行走与起身联合任务。联合任务的模仿学习采用同批起身、行走任务的最终 checkpoint 作为两位教师。

<a id="skills-1"></a>

### 启动一次完整队列

服务器上的训练环境见 [环境配置](training.md#environment)。仓库的 `scripts/train_flat_skills.py` 应位于下列项目根目录的 scripts 子目录。先检查 GPU 和磁盘，确认 GPU 0 可用；已经启动队列时使用下一节的查看命令。

```bash
cd "$OPENMD_ROOT"
nvidia-smi
df -h .
systemd-run --user --unit=openmd-flat-skills-10000-s42 \
  "$PWD/microduck_rl/.venv/bin/python" "$PWD/scripts/train_flat_skills.py" all
```

每个子进程调用上游的 `run_train`，使用对应任务的默认奖励、仿真和学习配置，覆盖为 1024 个并行环境、seed 42、10000 次更新、仅在三个展示节点保存以及 TensorBoard 日志。新目录保存一条连续训练的各个阶段。这里选择固定训练预算，便于比较，收敛情况需要用单独评估判断。

<a id="skills-2"></a>

### 查看实际进度和产物

```bash
cd "$OPENMD_ROOT"
journalctl --user -u openmd-flat-skills-10000-s42 -n 20 --no-pager
tail -n 60 runs/flat_1024_s42_10000/standup/train.log
find runs/flat_1024_s42_10000 -name 'update_*.onnx' | sort
```

将 `standup` 换成 `sitstand`、`walk`、`groundpick`、`rightkick`、`leftkick`、`roulade` 或 `velstand` 即可查看对应日志。每个动作的子目录保存完整训练输出、TensorBoard 事件、参数和模型。RSL-RL 从零编号；更新 100 次得到 `model_99.pt`，更新 1000 次得到 `model_999.pt`，更新 10000 次得到 `model_9999.pt`。对应 ONNX 按实际更新次数命名为 `update_100.onnx`、`update_1000.onnx` 和 `update_10000.onnx`。队列检查三组文件并在正常退出后写入 `complete`。服务日志记录每项退出码。

训练队列和参数都可以直接在脚本里查看。[八动作训练脚本](../scripts/train_flat_skills.py)

<a id="skills-3"></a>

### 怎么看动作有没有学会

用相同的初始姿势和指令比较三个阶段，再换一组随机初始条件复测。起身看不同倒地朝向的起身成功率和起身后保持站立的时间；坐站看两种指令的成功率；行走看速度误差、横向偏移和摔倒率；联合任务同时看行走和跌倒恢复。踢球看命中率与球沿目标方向的位移；拾取看拾取成功率；前滚翻看是否完成整圈且恢复平衡。TensorBoard 的平均回报和 loss 用来解释学习过程，动作质量要从对应任务的回放和数值评估确认。

<a id="skills-4"></a>

### 在网页里看同一动作的三个阶段

在已建立端口转发的电脑上打开[实时仿真看板](http://127.0.0.1:18760/)。先选“策略类型”，再选“权重文件”。例如选“倒地起身”和 `update_10000.onnx`，主画面里的小鸭子会从面朝下开始尝试起身。右侧会显示当前回合、控制步和仿真时间。点击“从头运行”可用相同的初始随机种子 42 再看一次。

每一步，服务器把小鸭子的当前观测交给所选 ONNX，用它输出的动作推进一次 MuJoCo 仿真，再把新姿态送到网页。一个回合结束后会自动开始下一回合。切换权重会重新初始化仿真，新导出的阶段权重会自动出现在对应动作下。所有连接到同一看板的人共享当前选择和场景。

[动作对照表](gallery.md)中的视频供离线对照。要归档各阶段的录像，可在项目根目录启动录像队列。

```bash
cd "$OPENMD_ROOT"
systemd-run --user --unit=openmd-flat-replay-10000 \
  /bin/bash "$PWD/scripts/render_flat_queue.sh"
```

[录像队列](../scripts/render_flat_queue.sh) · [MuJoCo 录像脚本](../scripts/render_flat_skill.py) · [实时看板代码](../services/policy-gallery/viewer.py)

## 选做实验　续训与多卡调度

以下两段记录原实验的 GPU 分配，需要第二张可用的 GPU 和对应的检查点。

<a id="sitstand-extra"></a>

### 把坐站续训到 15000 轮

这次续训以 `sitstand/model_9999.pt` 为起点，在物理 GPU 1 上继续同一任务，1024 个环境、seed 42，追加 5000 次 PPO 更新。训练日志使用从零开始的编号 10000 至 14999。最终录像显示 STAND/SIT 指令和机身高度。[续训代码](../scripts/resume_sitstand.py) · [录像代码](../scripts/render_flat_skill.py)

这段 15000 轮的回放从 6.8 厘米开始。站立指令（STAND）下，第 2 秒和第 4 秒的机身高度都为 9.3 厘米，仍低于 11.5 厘米的参考高度。坐下指令（SIT）下，第 7.92 秒降到了 6.5 厘米。点击动图可在原始录像左上角核对指令、时间和高度。

[![坐下与站起 · 15000 次更新 · 8.04 秒](../runs/2026-11-30-flat-skills/sitstand-15000.gif)](../runs/2026-11-30-flat-skills/sitstand-15000.mp4)

```bash
cd "$OPENMD_ROOT"
systemd-run --user --unit=openmd-sitstand-15000 \
  --setenv=CUDA_VISIBLE_DEVICES=1 --setenv=OMP_NUM_THREADS=4 \
  --setenv=PYTHONUNBUFFERED=1 --setenv=MUJOCO_GL=egl --setenv=WANDB_MODE=offline \
  "$PWD/microduck_rl/.venv/bin/python" "$PWD/scripts/resume_sitstand.py"
journalctl --user -u openmd-sitstand-15000 -f
```

### 让前滚翻和坐站共享 GPU 1

坐站续训期间，前滚翻作为独立进程使用同一张卡，分别保存模型和日志。前滚翻仍使用 1024 个环境、seed 42，展示 100、1000、10000 次更新。该次运行的启动命令如下。

```bash
cd "$OPENMD_ROOT"
mkdir -p runs/flat_1024_s42_10000/roulade
systemd-run --user --unit=openmd-roulade-gpu1 \
  --property=StandardOutput=append:"$PWD/runs/flat_1024_s42_10000/roulade/train.log" \
  --property=StandardError=inherit --setenv=CUDA_VISIBLE_DEVICES=1 \
  "$PWD/microduck_rl/.venv/bin/python" "$PWD/scripts/train_flat_skills.py" roulade
```

---

选一个任务，写下指令、初始姿势、评估时长和成功条件，再比较不同训练阶段。回到[动作表](gallery.md)时，区分录像能说明什么、哪些结论需要重复测试。

[← 04　第一次训练与导出](training.md)　·　[课程目录](../README.md)
