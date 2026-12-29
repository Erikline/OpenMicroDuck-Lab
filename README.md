<a id="home"></a>
<a id="home-3"></a>

# OpenMicroDuck Lab

**跟着一只双足小鸭子学强化学习与机器人调试。** 从一次跌倒看懂 PPO 怎样改进动作，再用真实的训练日志和关节读数检验自己的判断。

[English](README.en.md)　·　[系统架构](docs/architecture.md)　·　[硬件清单](docs/hardware.md)　·　[故障排查](docs/troubleshooting.md)　·　[参与项目](CONTRIBUTING.md)

[![点击播放八项 MuJoCo 仿真任务的训练对照，三栏依次为 100、1,000 和 10,000 次更新](media/cover.jpg)](media/ppo.mp4)

**[▶ 播放 32 秒对照短片](media/ppo.mp4)**　·　[逐个动作查看完整回放](docs/gallery.md)

先看起身。三个画面对应同一任务的 **100、1,000、10,000 次 PPO 更新**。右边的小鸭子先撑起身体。接着看它的脚，双脚落地后，它能保持平衡多久？短片只截取每段回放的前四秒，提前结束会显示 *Replay ended*。要判断后续表现，可以点开完整回放。

## 第一问　能站稳，就能走直吗？

换到直行任务。给三只虚拟小鸭子相同的指令，每秒向前走 20 厘米，不转弯。**这次比较的是另外三套策略**，从左到右是训练 5 轮、300 轮和 JoyandAI 参考策略。

[![三种行走策略的单次回放，点击查看完整 MP4](runs/2026-11-28-a100-300/compare-preview.gif)](runs/2026-11-28-a100-300/compare.mp4)

再把每套策略放进 32 个仿真环境，观察 10 秒。先看有多少只走完全程，再看它们朝向哪里。

| 策略与原始记录 | 走满 10 秒 | 末端绝对航向变化中位数 |
| --- | ---: | ---: |
| [5 轮](runs/2026-11-28-a100-300/eval-5.json) | 17 / 32 | 10.0° |
| [300 轮](runs/2026-11-28-a100-300/eval-300.json) | 32 / 32 | 100.7° |
| [JoyandAI 参考策略](runs/2026-11-28-a100-300/eval-official.json) | 32 / 32 | 31.8° |

300 轮策略全部走满了 10 秒，末端朝向却偏了约四分之一圈。那 5 轮策略的 10° 是不是更好？**航向统计只包含走完全程的样本**，5 轮组有 15 次提前结束。只按最后一列排名，就漏掉了这些跌倒。

[看俯视轨迹，分清身体朝向和实际路线 →](docs/evaluation.md#walk300-4)

## 仿真课　从看懂回放到自己训练

前三课用浏览器就能学。第一次接触强化学习，建议按顺序阅读。已经熟悉 PPO 的读者可以从第 4 课开始。

| 课程 | 这节课要回答的问题 | 动手做 |
| --- | --- | --- |
| 01　[动作对照](docs/gallery.md) | 看起来站起来了，身体真的够高吗？ | 对照坐站录像与目标高度 |
| 02　[PPO 与奖励](docs/ppo.md) | 向前摔也能产生位移，怎样给迈步打分？ | 算一次走偏损失的奖励 |
| 03　[评估与读图](docs/evaluation.md) | 回报在涨，路线为什么还会弯？ | 对照轨迹、终点和训练曲线 |
| 04　[第一次训练](docs/training.md) | 怎样知道训练和导出都跑通了？ | 在 NVIDIA Linux 主机上完成 5 轮训练 |
| 05　[八个任务](docs/skills.md) | 换一个动作，应该怎样评价？ | 选择检查点，回放并比较结果 |

## 实机课　从读数开始

这条路线可以单独学习。**实机目前完成了受支撑迈步，落地测试在起身阶段触发前倾保护，独立行走仍待验证。** 上面的动作视频均来自 MuJoCo 仿真。

| 手边有什么 | 从这里开始 | 做到哪一步 |
| --- | --- | --- |
| Radxa 主板与机器人 | [A　连接主板与查询关节](docs/board.md) | 核对总线设备，保存只读快照 |
| 只有电脑 | [B　复核关节零位](docs/calibration.md) | 用归档 CSV 解释左脚踝重新摆放后的偏差 |
| 一段中文录音 | [选修　离线语音预览](docs/voice.md) | 检查口令识别，无需启动关节控制 |

## 在本地跟做

已有 Git 和 Python 3 的读者可以先复算一次左脚踝读数。以下命令不连接机器人，也不需要 GPU。

~~~sh
git clone https://github.com/Erikline/OpenMicroDuck-Lab.git
cd OpenMicroDuck-Lab
python3 scripts/summarize_readings.py runs/2026-12-19-leg-calibration/readings.csv --id 24
~~~

找到最后一行的 `064600Z`。这组 12 次读数在 **−1.49° 到 −1.32°** 之间。再往上找 `064019Z`，当时的读数接近 −13°。两次之间没有重新写零。[看看实验中改变了什么](docs/calibration.md)。

---

[实验归档](runs/)　·　[工具脚本](scripts/)　·　[仿真看板](services/policy-gallery/)　·　[贡献指南](CONTRIBUTING.md)

<details>
<summary>旧版章节索引</summary>

<a id="lessons-5"></a><a id="仿真录像"></a>

[01　看动作，找出差别](docs/gallery.md)

<a id="lessons-1"></a><a id="lessons"></a><a id="lessons-2"></a><a id="rewards"></a><a id="rewards-1"></a><a id="rewards-2"></a><a id="rewards-3"></a>

[02　从一次跌倒理解 PPO](docs/ppo.md)

<a id="evaluation"></a><a id="lessons-4"></a><a id="walk300-2"></a><a id="home-1"></a><a id="walk300-4"></a><a id="home-2"></a><a id="walk300-1"></a>

[03　怎样判断它走得好不好](docs/evaluation.md)

<a id="environment"></a><a id="environment-1"></a><a id="environment-2"></a><a id="environment-3"></a><a id="environment-4"></a><a id="lessons-3"></a>

[04　第一次训练与导出](docs/training.md)

<a id="skills"></a><a id="skills-1"></a><a id="skills-2"></a><a id="sitstand-extra"></a><a id="skills-3"></a><a id="skills-4"></a>

[05　把训练扩展到八个任务](docs/skills.md)

<a id="hardware"></a><a id="zero"></a>

[实机 A　从主板连接到关节读数](docs/board.md)

<a id="leg-check"></a><a id="head-check"></a>

[实机 B　用归档数据复核零位](docs/calibration.md)

</details>
