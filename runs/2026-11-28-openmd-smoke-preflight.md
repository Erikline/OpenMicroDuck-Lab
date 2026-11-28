# OpenMD PPO 冒烟测试资源检查 · 2026-11-28

状态为资源检查完成，训练未启动。服务器时间 16:29:27 至 16:29:49。SSH 默认通道在握手阶段超时，使用本机已有的同一目标备用路由成功登录。未修改 SSH 配置。

## 实际执行的资源检查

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

## 执行决定与待运行命令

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
