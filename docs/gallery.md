[课程目录](../README.md)　·　[02　从一次跌倒理解 PPO →](ppo.md)

# 01　看动作，找出差别

选一行动作，先看小鸭子能否完成动作，再看它能不能恢复平衡。只需要浏览器。

**第一次看，先找第二行「坐下与站起」。** 观察脚底接触地面后机身升高了多少，再对照表下的高度记录。

八个任务分别训练。沿同一行从左往右看，可以比较同一套策略更新 100、1000、10000 次时的表现。每格都是一次实际回放，点击动图可看原始 MP4。

| 平地动作 | 100 次 PPO 更新 | 1000 次 PPO 更新 | 10000 次 PPO 更新 | 公开参考权重 |
|---|---|---|---|---|
| 倒地起身 | [![standup-100 · 面朝下起身 · 6 秒](../runs/2026-11-30-flat-skills/standup-100.gif)](../runs/2026-11-30-flat-skills/standup-100.mp4) | [![standup-1000 · 面朝下起身 · 6 秒](../runs/2026-11-30-flat-skills/standup-1000.gif)](../runs/2026-11-30-flat-skills/standup-1000.mp4) | [![standup-10000 · 回放 · 6 秒](../runs/2026-11-30-flat-skills/standup-10000.gif)](../runs/2026-11-30-flat-skills/standup-10000.mp4) | [![DuckBuddy · HD-1910 起身在 OpenMD 中的回放](../runs/community-duckbuddy-da1db35/standup/update_community.gif)](../runs/community-duckbuddy-da1db35/standup/update_community.mp4) |
| 坐下与站起 | [![sitstand-100 · 回放 · 8.04 秒](../runs/2026-11-30-flat-skills/sitstand-100.gif)](../runs/2026-11-30-flat-skills/sitstand-100.mp4) | [![sitstand-1000 · 回放 · 8.04 秒](../runs/2026-11-30-flat-skills/sitstand-1000.gif)](../runs/2026-11-30-flat-skills/sitstand-1000.mp4) | [![sitstand-10000 · 回放 · 8.04 秒](../runs/2026-11-30-flat-skills/sitstand-10000.gif)](../runs/2026-11-30-flat-skills/sitstand-10000.mp4) | [![官方坐下与站起回放](../runs/official-b68c608/sitstand.gif)](../runs/official-b68c608/sitstand.mp4) |
| 平地行走 | [![walk-100 · 回放 · 1.8 秒](../runs/2026-11-30-flat-skills/walk-100.gif)](../runs/2026-11-30-flat-skills/walk-100.mp4) | [![walk-1000 · 回放 · 8.04 秒](../runs/2026-11-30-flat-skills/walk-1000.gif)](../runs/2026-11-30-flat-skills/walk-1000.mp4) | [![walk-10000 · 回放 · 8.04 秒](../runs/2026-11-30-flat-skills/walk-10000.gif)](../runs/2026-11-30-flat-skills/walk-10000.mp4) | [![官方平地行走回放](../runs/official-b68c608/walk.gif)](../runs/official-b68c608/walk.mp4) |
| 地面拾取 | [![groundpick-100 · 回放 · 0.24 秒](../runs/2026-11-30-flat-skills/groundpick-100.gif)](../runs/2026-11-30-flat-skills/groundpick-100.mp4) | [![groundpick-1000 · 回放 · 8.04 秒](../runs/2026-11-30-flat-skills/groundpick-1000.gif)](../runs/2026-11-30-flat-skills/groundpick-1000.mp4) | [![地面拾取 · 10000 次更新 · 8.04 秒](../runs/2026-11-30-flat-skills/groundpick-10000.gif)](../runs/2026-11-30-flat-skills/groundpick-10000.mp4) | [![官方地面拾取回放](../runs/official-b68c608/groundpick.gif)](../runs/official-b68c608/groundpick.mp4) |
| 右脚踢球 | [![右脚踢球 · 100 次更新 · 5 秒](../runs/2026-11-30-flat-skills/rightkick-100.gif)](../runs/2026-11-30-flat-skills/rightkick-100.mp4) | [![右脚踢球 · 1000 次更新 · 5 秒](../runs/2026-11-30-flat-skills/rightkick-1000.gif)](../runs/2026-11-30-flat-skills/rightkick-1000.mp4) | [![右脚踢球 · 10000 次更新 · 5 秒](../runs/2026-11-30-flat-skills/rightkick-10000.gif)](../runs/2026-11-30-flat-skills/rightkick-10000.mp4) | [![官方右脚踢球回放](../runs/official-b68c608/rightkick.gif)](../runs/official-b68c608/rightkick.mp4) |
| 左脚踢球 | [![左脚踢球 · 100 次更新 · 5 秒](../runs/2026-11-30-flat-skills/leftkick-100.gif)](../runs/2026-11-30-flat-skills/leftkick-100.mp4) | [![左脚踢球 · 1000 次更新 · 5 秒](../runs/2026-11-30-flat-skills/leftkick-1000.gif)](../runs/2026-11-30-flat-skills/leftkick-1000.mp4) | [![左脚踢球 · 10000 次更新 · 5 秒](../runs/2026-11-30-flat-skills/leftkick-10000.gif)](../runs/2026-11-30-flat-skills/leftkick-10000.mp4) | [![Pollen Robotics · 原版左踢（跨机型）在 OpenMD 中的回放](../runs/community-duckbuddy-da1db35/leftkick/update_community.gif)](../runs/community-duckbuddy-da1db35/leftkick/update_community.mp4) |
| 前滚翻 | [![前滚翻 · 100 次更新 · 5 秒](../runs/2026-11-30-flat-skills/roulade-100.gif)](../runs/2026-11-30-flat-skills/roulade-100.mp4) | [![前滚翻 · 1000 次更新 · 5 秒](../runs/2026-11-30-flat-skills/roulade-1000.gif)](../runs/2026-11-30-flat-skills/roulade-1000.mp4) | [![前滚翻 · 10000 次更新 · 5 秒](../runs/2026-11-30-flat-skills/roulade-10000.gif)](../runs/2026-11-30-flat-skills/roulade-10000.mp4) | [![官方前滚翻回放](../runs/official-b68c608/roulade.gif)](../runs/official-b68c608/roulade.mp4) |
| 行走与跌倒恢复 | [![行走与跌倒恢复 · 100 次更新 · 8.04 秒](../runs/2026-11-30-flat-skills/velstand-100.gif)](../runs/2026-11-30-flat-skills/velstand-100.mp4) | [![行走与跌倒恢复 · 1000 次更新 · 8.04 秒](../runs/2026-11-30-flat-skills/velstand-1000.gif)](../runs/2026-11-30-flat-skills/velstand-1000.mp4) | [![行走与跌倒恢复 · 10000 次更新 · 8.04 秒](../runs/2026-11-30-flat-skills/velstand-10000.gif)](../runs/2026-11-30-flat-skills/velstand-10000.mp4) | [![官方行走与跌倒恢复回放](../runs/official-b68c608/velstand.gif)](../runs/official-b68c608/velstand.mp4) |

最后一列有六项使用 JoyandAI 的官方 ONNX，另外两项的来源见表下说明。所有录像都在本项目对应的 OpenMD 任务里以 seed 42 运行。点击动图可看完整录像。官方的 `OpenMD_stand.onnx` 对应「行走与跌倒恢复」；独立倒地起身和左脚踢球在这个版本中没有单独发布。六个官方文件已按 JoyandAI 清单核对 SHA-256。[官方模型清单](https://github.com/JoyandAI/OpenMicroDuck/blob/b68c608e65d55a064b5d9e27f97d84e905862bdc/policies/OpenMD_policy_settings_20261028.json)

**另外两份权重从哪里来？** 倒地起身使用 DuckBuddy 为 HD-1910 训练的 `hd1910_stand_noise10_9997.onnx`，在这段 6 秒回放中，小鸭子从面朝下撑起，随后用双脚站住。左脚踢球使用 Pollen Robotics 的原版 MicroDuck 策略 `ball_kick_left.onnx`；DuckBuddy 保存的副本与 Pollen 模型库中的文件哈希一致。这段 5 秒的跨机型回放中，可以看到球从脚边被踢出，鸭子随后重新站稳。[DuckBuddy 起身策略](https://github.com/Animan-AI/DuckBuddy/blob/da1db3534453afff48f71e873f96bfd28c4a420d/training/policies/README.md) · [左踢来源记录](https://github.com/Animan-AI/DuckBuddy/blob/da1db3534453afff48f71e873f96bfd28c4a420d/policies/README.md#provenance) · [Pollen 原始权重](https://huggingface.co/pollen-robotics/microduck-policies/blob/236d1835b03ac7b45d962efbf2fe3a6940206112/ball_kick_left.onnx)

**看坐站时，可以留意它到底站了多高。** 在第 10000 轮权重的一次回放中，收到站立指令后，机身从约 6.8 厘米升到 9.5 厘米，低于 11.5 厘米的参考高度；随后收到坐下指令，降到约 6.3 厘米，接近 6.0 厘米的坐姿目标。续训到 15000 轮后，我们用相同的种子又录了一次，供两次对照。[15000 轮带高度标注的录像与续训命令](skills.md#sitstand-extra)

表格使用归档录像，无需连接服务器。自行部署后，可用[实时看板](skills.md#skills-4)切换权重。

<details>
<summary>八个动作对应哪些上游任务和官方权重？</summary>

<a id="lessons-5"></a>

### 还能学哪些动作

固定版本的上游代码为 OpenMD 注册了 **7 类动作、14 个基础任务**。地形、是否模拟齿隙和左右脚会产生不同任务。早期实验只训练行走。后来把左右脚踢球分开训练，就有了上面八行录像。

| 任务 | 小鸭子要学什么 | 官方可下载的策略 |
|---|---|---|
| Velocity | 随前后、侧向、转向速度指令移动 | OpenMD_walk.onnx |
| StandUp | 从指定初始姿态起立并站稳 | 有独立训练任务 |
| VelStand | 行走，并在跌倒后恢复 | OpenMD_stand.onnx 来自此类任务，官方放在站立槽 |
| SitStand | 按指令坐下、再站起 | OpenMD_sitstand.onnx |
| GroundPick | 俯身用喙触地，再起身 | OpenMD_ground_pick.onnx |
| BallKick | 用指定的左脚或右脚踢球 | OpenMD_kick_right.onnx；左踢可自行训练 |
| Roulade | 向前滚翻并落地 | OpenMD_roulade.onnx |

选新动作时，先核对对应的任务 ID 和机器人场景，再加载匹配的权重。实时看板和归档录像都按动作加载对应的任务环境。平地行走使用带齿隙的 OpenMD 模型。[上游任务与物理模型对照](https://github.com/JoyandAI/microduck_rl/blob/c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77/docs/OpenMicroDuck_retrain_guide.md) · [官方六个 ONNX 文件](https://github.com/JoyandAI/OpenMicroDuck/tree/b68c608e65d55a064b5d9e27f97d84e905862bdc/policies)

八种平地动作的训练命令、权重编号和评估方法见[多动作训练指南](skills.md#skills)。

</details>

---

看坐站录像时，用机身高度检查它是否真的站够高。接下来我们换成行走任务，看看训练程序怎样给每一步打分。

[课程目录](../README.md)　·　[02　从一次跌倒理解 PPO →](ppo.md)
