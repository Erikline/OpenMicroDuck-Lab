# 五轮 PPO 的 ONNX 闭环回放

使用上级目录 policy.onnx（SHA-256 d337186258e01329e024cf87165269d4b71088b988b3baed0ff29c41e27a4551）和原训练提交的 OpenMD 带回差行走任务 play 配置。在同一 seed 42 仿真会话中连续 reset 三次，每步从当前 61 维观测计算 14 维动作，物理在 A100 上运行。前向指令 0.20 m/s，侧向、偏航、头和身体指令为零；关闭外加推扰。每次最多观察 4 秒，达到终止条件时保留最后姿态。三次均触发 fell_over，具体时间和沿初始朝向的基座位移见 results.json。位移包含前倾和跌倒。

服务器脚本位于训练仓库的同级目录 replay-smoke。以下命令在训练仓库运行。模拟输出包括实际 MuJoCo 编译模型 scene.mjb 与 50 Hz 的 qpos 序列。渲染器按记录的姿态绘帧。视频每次先原速再四分之一速，终止帧短暂停留。网页展示同一组轨迹，支持旋转视角、速度、暂停和选帧；网页将每次试验的初始水平位置移至原点，保留相对位移。

~~~bash
cd /home/students/user/myf/OpenMicroDuck-Lab/microduck_rl
CUDA_VISIBLE_DEVICES=0 OMP_NUM_THREADS=4 MUJOCO_GL=egl .venv/bin/python -u ../replay-smoke/simulate.py
MUJOCO_GL=egl .venv/bin/python ../replay-smoke/render.py
nohup .venv/bin/python -u ../replay-smoke/viewer.py > ../replay-smoke/viewer.log 2>&1 </dev/null &
~~~

服务监听服务器 127.0.0.1:18759。本机通过 SSH 将 127.0.0.1:18759 转发到服务器同一端口。视频为 960 × 576、25 fps、590 帧。归档的 episode-*.npy 保存各次仿真的姿态。
