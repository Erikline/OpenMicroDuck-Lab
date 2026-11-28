# OpenMD 行走训练与官方策略对照

2026-11-28，在 A100 上从头训练 OpenMD 带回差行走任务，1,024 个环境，300 轮，seed 42，24 步/环境/轮，共 7,372,800 个环境步。源码为 JoyandAI/microduck_rl 的 openmd-training 提交 c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77。训练仓库工作树干净，PPO 和奖励配置沿用上游。本次增加并行采样规模与迭代数。训练器记录的学习循环 10 分 57 秒。全部 TensorBoard 标量有限，300 轮 nan_state 均为零。训练平均回报由首轮 −0.392 变为末轮 15.900，训练平均回合长度由 23.53 步变为 234.37 步。检查了四个 checkpoint 内的数值张量及自动导出的 ONNX。实际训练脚本、配置、完整训练日志、TensorBoard 事件、模型及散列均在本目录。

~~~bash
cd ~/OpenMicroDuck-Lab/microduck_rl
CUDA_VISIBLE_DEVICES=0 OMP_NUM_THREADS=4 PYTHONUNBUFFERED=1 \
  .venv/bin/train Mjlab-Velocity-Flat-Backlash-OpenMD \
  --env.scene.num-envs 1024 --agent.max-iterations 300 \
  --agent.seed 42 --agent.save-interval 100 \
  --agent.logger tensorboard --agent.run-name walk_a100_1024x300_s42
~~~

## 同条件对照

预训练对照来自 [JoyandAI 的 OpenMD_walk.onnx 与发布说明](https://github.com/JoyandAI/OpenMicroDuck/tree/b68c608e65d55a064b5d9e27f97d84e905862bdc/policies)。按官方 JSON 验证其 SHA-256 为 24267be20b81ecfea545512d1832f4c9a49d416dc35fde2314c8505760e99402。该文件对应行走 m9999。

三套权重均使用上游 scripts/eval_straightness.py，OpenMD 带回差 play 环境、指令 vx=0.2 m/s、vy=wz=0、头身指令固定为零，外加推扰移除；32 个环境、seed 42、无预热、10 秒窗口。详见 test-straight.sh 和三个 eval JSON（含逐环境结果）。该脚本以**初始朝向**衡量前进。速度样本要求至少观测 5 秒，未满足条件者仍计入存活率分母。末端航向为累计航向变化的绝对值；下表航向统计只含走满 10 秒的环境。

|权重|满 10 秒|前向速度中位数 m/s|有效速度样本|满时环境末端绝对航向变化中位数|
|---|---:|---:|---:|---:|
|5 轮|17/32|0.00063|19|10.0°|
|300 轮|32/32|0.03380|32|100.7°|
|JoyandAI m9999|32/32|0.11514|32|31.8°|

300 轮权重相较 5 轮提高了本次回放中的存活率，零转向指令下仍有明显偏航。官方权重在同一环境能持续前进，实测速度低于目标 0.2 m/s。有限的测试条件覆盖直行，不覆盖各种地形、转向和扰动。5 轮试验和 300 轮试验的并行环境数不同，无法逐项归因训练收益。当前训练配置中，动作变化惩罚的第一个后续阶段在每环境累计 12,000 步（500 轮）才触发；300 轮还处在其初期阶段。

## 观看短回放

gallery 保存各权重的三次 4 秒单环境固定指令回放及 qpos。compare.mp4 取每套权重的第一个试验，并排展示原速及半速动作。三条轨迹的初始 qpos 一致。某条轨迹提前触发 70° 倾斜终止条件时，该画面停在终止帧，标记 FALL / held。300 轮策略在这三次短窗口内均存活，分别前进 0.630、0.567、0.507 米；官方策略分别前进 0.512、0.477、0.483 米。短窗口和 32 环境测试的初始状态与长度不同，请结合 10 秒速度和航向数据解读。指标、公开权重和所有测试均来自离线仿真。
