# 复现实验的环境配置

本页记录 2026-11-28 两次 OpenMD 行走训练实际使用的环境。阅读视频、轨迹和曲线只需要浏览器；以下步骤用于在 NVIDIA Linux 服务器上重新训练。Radxa 上的 Debian 与舵机通信工具属于硬件实验。

## 训练机和软件版本

| 组件 | 本次实测配置 |
|---|---|
| 服务器 | Linux x86_64；两张 NVIDIA A100 PCIe 40 GB，训练绑定其中一张。归档记录未采集服务器的 Linux 发行版小版本。 |
| NVIDIA 驱动 | 580.178.04；驱动报告 CUDA 兼容版本 13.0 |
| Python 与包管理 | CPython 3.12.3、uv 0.13.10；训练工程使用独立的 `.venv` |
| 深度学习 | PyTorch 2.9.1+cu128，PyTorch 报告 CUDA 12.8 |
| 物理仿真 | MuJoCo 3.10.0、mujoco-warp 3.8.1、warp-lang 1.12.0；Warp 启动日志报告 CUDA Toolkit 12.9 |
| 环境与训练算法 | MJLab 1.3.0、rsl-rl-lib 5.0.1；BAM 使用训练仓库内的 `vendor/bam` |
| 推理与日志 | ONNX Runtime 1.24.4、TensorBoard 2.20.0、NumPy 2.4.1 |

驱动、PyTorch 和 Warp 各自报告的 CUDA 版本描述不同层次。复现时可分别对照驱动输出、PyTorch 的实际 CUDA 运算和 Warp 启动信息。[GPU 快照](../runs/2026-11-28-a100-smoke/pretrain-gpu.txt) · [完整依赖清单](../runs/2026-11-28-a100-smoke/packages.txt) · [安装日志](../runs/2026-11-28-a100-smoke/setup.log) · [训练启动日志](../runs/2026-11-28-a100-smoke/train.log)

## 已迁移的实验服务器

现有源码、依赖和权重已迁到 `/home/students/user/myf/OpenMicroDuck-Lab`。登录服务器后可直接使用已有虚拟环境：

```bash
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
pwd -P
.venv/bin/python --version
```

接着运行[第三课的训练命令](learning-guide.md#第三课复现训练并验收权重)。以下安装段供首次搭建新的训练环境时使用。

## 首次安装

先执行 `uname -m`、`nvidia-smi` 和 `df -h .`，确认 CPU 架构、获分配的 GPU 和目录余量。以下命令从可写目录执行，使用上游仓库的固定提交、系统 Python 3.12 和项目专用缓存。若 PATH 中尚无 uv，可先按[本次实验的安装记录](../runs/2026-11-28-a100-smoke/README.md)把 uv 安装到项目目录。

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

本次安装中 `uv pip check` 通过，任务预检识别出 HD-1910 m6，行走任务绑定 `get_openmd_walk_backlash_spec`。完成预检后，可接着运行[第三课的 5 轮冒烟测试](learning-guide.md#第三课复现训练并验收权重)。[原始预检输出](../runs/2026-11-28-a100-smoke/task-check.txt)

## 小鸭子在哪种仿真环境里训练？

| 配置 | 本次实验的实际取值及含义 |
|---|---|
| 地形与任务 | `Mjlab-Velocity-Flat-Backlash-OpenMD`，平面地形，关节模型包含传动齿隙 |
| 执行器 | HD-1910，BAM m6；仿真配置 `kp_fw=5`、`vin_range=(7.1, 7.9)` V |
| 时间尺度 | 物理步长 0.005 秒；每 4 个物理步更新一次动作，即策略以 50 Hz 控制 |
| 策略与回合 | Actor 读取 61 维观测，输出 14 维动作；训练回合上限 20 秒，机身倾斜超过 70° 触发跌倒终止 |
| 训练指令 | 平面速度配置范围为前后 −0.4 至 0.4 m/s、左右 −0.3 至 0.3 m/s，转向角速度 −1 至 1 rad/s；速度命令重采样间隔为 3 至 8 秒 |
| 两次训练 | 64 个环境 × 5 轮与 1,024 个环境 × 300 轮；均使用 seed 42，每环境每轮采样 24 步 |

俯视轨迹的直行评估使用同一任务的 `play` 配置，把前进指令固定为 **0.20 m/s**，横移、转向、头身指令固定为零，移除外加推扰。三次单环境回放各观察最多 4 秒并保存逐帧姿态；另一组用 32 个环境各观察最多 10 秒，保存位移与航向统计。这解释了为什么评估图中有一条固定的直行参考线，而训练本身覆盖多个指令方向。[训练环境参数](../runs/2026-11-28-a100-300/params/env.yaml) · [PPO 参数](../runs/2026-11-28-a100-300/params/agent.yaml) · [回放配置](../services/policy-gallery/evaluate.py) · [32 环境评估命令](../runs/2026-11-28-a100-300/test-straight.sh)
