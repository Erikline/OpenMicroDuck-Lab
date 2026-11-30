# 在 MuJoCo 中比较同一个动作训练到第 100、1000、10000 次的表现

本批次使用 JoyandAI 的 `openmd-training` 分支，提交为 `c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77`。每个动作单独训练一套策略。服务器逐个运行起身、坐站、带传动间隙的行走、地面拾取、右脚踢球、左脚踢球、前滚翻，以及带传动间隙的行走与起身联合任务。联合任务的模仿学习采用同批起身、行走任务的最终 checkpoint 作为两位教师。

## 启动一次完整队列

服务器上的训练环境见 [环境配置](environment.md)。仓库的 `scripts/train_flat_skills.py` 应位于下列项目根目录的 scripts 子目录。先检查 GPU 和磁盘，确认 GPU 0 可用；已经启动队列时使用下一节的查看命令。

```bash
cd /home/students/user/myf/OpenMicroDuck-Lab
nvidia-smi
df -h .
systemd-run --user --unit=openmd-flat-skills-10000-s42 \
  "$PWD/microduck_rl/.venv/bin/python" "$PWD/scripts/train_flat_skills.py" all
```

每个子进程调用上游的 `run_train`，使用对应任务的默认奖励、仿真和学习配置，覆盖为 1024 个并行环境、seed 42、10000 次更新、仅在三个展示节点保存以及 TensorBoard 日志。新目录保存一条连续训练的各个阶段。这里选择固定训练预算，便于比较，收敛情况需要用单独评估判断。

## 查看实际进度和产物

```bash
cd /home/students/user/myf/OpenMicroDuck-Lab
journalctl --user -u openmd-flat-skills-10000-s42 -n 20 --no-pager
tail -n 60 runs/flat_1024_s42_10000/standup/train.log
find runs/flat_1024_s42_10000 -name 'update_*.onnx' | sort
```

将 `standup` 换成 `sitstand`、`walk`、`groundpick`、`rightkick`、`leftkick`、`roulade` 或 `velstand` 即可查看对应日志。每个动作的子目录保存完整训练输出、TensorBoard 事件、参数和模型。RSL-RL 从零编号；更新 100 次得到 `model_99.pt`，更新 1000 次得到 `model_999.pt`，更新 10000 次得到 `model_9999.pt`。对应 ONNX 按实际更新次数命名为 `update_100.onnx`、`update_1000.onnx` 和 `update_10000.onnx`。队列检查三组文件并在正常退出后写入 `complete`。服务日志记录每项退出码。

## 怎么看动作有没有学会

用相同的初始姿势和指令比较三个阶段，再换一组随机初始条件复测。起身看不同倒地朝向的起身成功率和起身后保持站立的时间；坐站看两种指令的成功率；行走看速度误差、横向偏移和摔倒率；联合任务同时看行走和跌倒恢复。踢球看命中率与球沿目标方向的位移；拾取看拾取成功率；前滚翻看是否完成整圈且恢复平衡。TensorBoard 的平均回报和 loss 用来解释学习过程，动作质量要从对应任务的回放和数值评估确认。

## 在网页里看同一动作的三个阶段

在已连接实验室服务器转发的 Mac 上打开 [仿真回放页](http://127.0.0.1:18760/)，展开“八个动作 · 分阶段仿真录像”，选择动作和更新次数。每段录像用对应任务的 MuJoCo 模型、该阶段的 ONNX 和 seed 42 重新运行一次，最多 8 秒，回合提前结束就停止录制。起身使用面朝下的初始条件。一个固定起点的录像可以说明这一次尝试发生了什么，估算成功率还需要更多初始条件。

后台的录像队列会在权重落盘后生成 MP4，网页只列出完整录像。复现时在项目根目录启动一次录像队列：

```bash
cd /home/students/user/myf/OpenMicroDuck-Lab
systemd-run --user --unit=openmd-flat-replay-10000 \
  /bin/bash "$PWD/scripts/render_flat_queue.sh"
```

已完成的首段实测录像为[倒地起身，第 100 次更新](../runs/2026-11-30-flat-skills/standup-100.mp4)。此次面朝下回放共 6 秒。
