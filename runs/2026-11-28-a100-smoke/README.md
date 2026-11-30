# OpenMD 行走 PPO 冒烟测试

2026-11-28 在一张 A100-PCIE-40GB 上完成 64 个仿真环境、5 次 PPO 迭代，seed 42。进程退出码 0。两张卡在安装前各占用 14 MiB，仅有 Xorg 图形进程。根分区和 /tmp 共用 2.9 TiB 文件系统，可用 1.6 TiB。驱动 580.178.04，Python 3.12.3，OpenMD 上游提交 c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77。

## 安装与执行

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

当时通过 Bash 启动训练。下方按迁移后的路径展示命令，原始日志保留当时的路径。完整脚本见 [train.sh](train.sh)，内部执行以下命令。

~~~bash
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
export CUDA_VISIBLE_DEVICES=0 OMP_NUM_THREADS=4 PYTHONUNBUFFERED=1
.venv/bin/train Mjlab-Velocity-Flat-Backlash-OpenMD --env.scene.num-envs 64 --agent.max-iterations 5 --agent.seed 42 --agent.logger tensorboard --agent.run-name smoke_a100_64x5_s42
~~~

## 结果

16:39:53 至 16:42:25（UTC+8），含首次 Warp 编译及退出，共 152 秒。训练器记录五轮累计约 10 秒。每轮 64 × 24 = 1536 个环境步，共 7680 步。每秒采样的整张 GPU 显存使用量最高 819 MiB。所有记录的 TensorBoard 标量有限，每轮 nan_state 均为 0。两个 checkpoint 各检查了 76 个张量，均为有限值。仿真仍有跌倒，五轮用于验证训练流程。启动时有 tyro 参数类型提示、执行器表达式同时匹配三个 site 的提示及 Warp API 弃用提示，全文在 train.log。

|迭代|平均回报|价值损失|吞吐（环境步/秒）|
|---:|---:|---:|---:|
|0|-0.3693|0.03904|468|
|1|-0.3447|0.05642|877|
|2|-0.3607|0.03776|876|
|3|-0.3933|0.03076|876|
|4|-0.3341|0.02635|846|

最终 checkpoint 为 model_4.pt。训练器自动写出的 ONNX 已用 scripts/check_openmd_training.py --onnx 验证输入输出及数值探针。此轮未单独评估步态。原始运行目录位于训练仓库的 logs/rsl_rl/openmd_velocity/20261128-164010_smoke_a100_64x5_s42。归档时移除终端颜色码，对事件文件名中的主机名做了替换，并将 ONNX 文件命名为 policy.onnx。params/ 保存实际生效的环境与 PPO 参数，scalars.json 包含全量标量，packages.txt 保存包版本。
