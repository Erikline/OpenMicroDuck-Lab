<a id="home-3"></a>
<a id="home"></a>

# OpenMicroDuck Lab

简体中文 · [English](README.en.md) · [系统架构](docs/architecture.md) · [硬件清单](docs/hardware.md) · [语音预览](docs/voice.md) · [排查问题](docs/troubleshooting.md) · [参与项目](CONTRIBUTING.md)

**[▶ 32 秒看完八种动作](media/ppo.mp4)** · [完整仿真录像](#仿真录像)

[![MuJoCo 起身对比，点击观看八种动作](media/cover.jpg)](media/ppo.mp4)

同一个起身任务，右侧的小鸭子已经站起来了，左边两只还在地上。三栏从左到右分别训练了 100、1,000 和 10,000 次 PPO 更新。每个任务展示开头 4 秒，提前结束的录像会显示「Replay ended」。画面经过居中裁切，完整视野和后续动作可在下方原片中查看。

如果这些实验对你有帮助，欢迎点右上角的 **Star** 收藏项目。

## 直行实验

**一只双足小鸭子，练了 300 轮，为什么还是走不直？**

[![MuJoCo 直行实验，左为 5 轮，中为 300 轮，右为官方策略](runs/2026-11-28-a100-300/compare-preview.gif)](runs/2026-11-28-a100-300/compare.mp4)

从左到右依次是训练 5 轮、300 轮和官方策略的仿真回放。另一次 32 环境测试中，300 轮策略全部走满 10 秒，但末端绝对航向变化的中位数达到 **100.7°**。点击动图查看录像，或[从俯视轨迹看它如何偏离路线](#walk300-4)。

| 想做什么 | 从这里开始 |
| --- | --- |
| 只看演示，无需 GPU | [八个动作的训练对比](#仿真录像) · [坐站高度](#sitstand-extra) |
| 在电脑上复现实验 | [训练环境](#environment) · [5 轮试跑](#lessons-3) · [读懂训练曲线](#walk300-1) |
| 手边有实体机器人 | [串口与供电](#hardware) · [读取关节](#zero) · [左脚踝复测](#leg-check) |

**实机进度**　已做受支撑迈步。落地测试在起身阶段触发前倾保护，独立行走待验证。页面中的动作录像均为仿真。

## OpenMicroDuck 上手指南：从 Radxa 串口到仿真里的第一步

先让电脑连上小鸭子的 Radxa 主板，确认总线上有哪些设备；再到 NVIDIA 服务器上，让虚拟小鸭子在 MuJoCo 中练习走路。前半部分用到 Mac、Radxa 和 Zero Robot HAT，后半部分只用 GPU 服务器。外壳修复后，我们又做了关节零位检查和受支撑迈步测试。只想学 PPO 的读者可以直接跳到仿真部分。

[连接 Radxa 和查询舵机](#hardware) · [分组检查关节零位](#zero) · [左右腿实测](#leg-check) · [头颈实测](#head-check) · [看动作录像](#仿真录像) · [理解 PPO](#lessons) · [搭建训练环境](#environment)

<a id="hardware"></a>

## 让 Radxa 找到舵机

### 1. 从 Mac 登录主板

给 Radxa ZERO 3W 装上写有 Debian 的 microSD 卡，开机并接入与 Mac 相同的局域网。在路由器的设备列表里找到主板当前的 IP。在 **Mac 终端**进入本仓库，填入主板地址，把查询脚本复制过去，再登录主板：

```bash
read -r RADXA_IP  # 输入主板的局域网 IP，按回车
scp scripts/scan_hd1910.py "radxa@$RADXA_IP:~/scan_hd1910.py"
ssh "radxa@$RADXA_IP"
```

以下命令在 **Radxa 的 SSH 终端**执行。先用 `hostname`、`uname -m` 和 `cat /etc/os-release` 确认连到了 ARM64 的 Debian 主板。

### 2. 确认 HAT 使用的串口

```bash
ls -l /dev/ttyS* /dev/ttyUSB* /dev/ttyACM* 2>/dev/null
grep -A 8 -E '^\[(platform|bus)\]' /etc/robot/robotd.toml
sudo fuser -v /dev/ttyS2
sudo dmesg | grep -Ei 'ttyS2|uart2'
```

我们看到的是 `open_microduck`、驱动 `hd1910` 和端口 `/dev/ttyS2`。这一步说明 Linux 找到了 UART2 控制器。等串口空闲后，再用下一步的 PING 确认设备在线；如果 `fuser` 列出了进程，先查清它正在做什么。

### 3. 给舵机总线供电，查询设备 ID

扫描前先按[串口占用检查](#zero)确认没有运动程序使用总线。Radxa 可以靠 USB-C 开机，舵机电源由 HAT 单独提供。此前我们只给主板供电时，扫描结果为空。按板上标识核对极性、给 HAT 接好匹配的 7.4 V 2S 电池后，同一条命令收到了回应。

```bash
/usr/bin/python3 -c 'import serial; print(serial.__version__)'
# 如果提示缺少 serial，在 Radxa 上安装
# sudo apt update && sudo apt install -y python3-serial
sudo /usr/bin/python3 ~/scan_hd1910.py
```

脚本以 1000000 bps 向 ID 0–253 发送 FT-HLS PING。我们收到 **16 个响应**：右腿 10–14、左腿 20–24、头颈和嘴部 30–34，另有 IMU 桥接模块 200。这里验证的是总线收发。编码器读数、IMU 数据质量和关节运动还需要另外验证。[只读扫描脚本](scripts/scan_hd1910.py)

<a id="zero"></a>

## 第一次检查关节零位

PING 只能告诉你舵机在线。要知道小鸭子“觉得自己的膝盖弯了多少”，还得读编码器。第一次做，建议先完成下面的只读检查，能解释读数后再考虑写零位。

### 1. 确认谁在控制关节

先托稳躯干，让双腿卸力。关闭可能发出动作的控制页面。以下命令在 **Radxa** 上运行。

```bash
hostname
robotctl version
robotctl health
systemctl is-active robotd
pgrep -ax robotd
sudo fuser -v /dev/ttyS2
```

我们最初只有运行时程序，后来手动注册了服务。服务未启动时，`robotctl health` 可能提示找不到 socket。做串口检查时，预期 `robotd` 为 `inactive`，后两条命令没有进程输出。若有程序占用串口，先查明用途，按该程序的正常操作退出。别为了消除报错启动关节初始化，也不要在机器人靠舵机支撑时直接切断扭矩。

### 2. 把工具复制到主板

在 **Mac** 新开一个终端，进入这个仓库的根目录。运行第一行后输入主板 IP 并回车。下面用的是仓库里的 [分组校准工具](scripts/hd1910_zero.py)，无需主板上原有的实验脚本。

```bash
read -r RADXA_IP
scp scripts/hd1910_zero.py "radxa@$RADXA_IP:~/hd1910_zero.py"
ssh "radxa@$RADXA_IP"
```

回到 **Radxa**，使用与上面扫描时相同的系统 Python。普通登录用户需要有串口读写权限。先读全身，保存第一次快照。

```bash
id
ls -l /dev/ttyS2
/usr/bin/python3 -c 'import serial; print(serial.__version__)'
/usr/bin/python3 ~/hd1910_zero.py all
```

工具会在 `~/openmd-calibration/` 保存带 UTC 时间的 JSON，包含原始偏移量、位置、扭矩和寄存器数据。记下 `BACKUP` 后的文件路径。这里的备份用来对照，工具没有自动回滚功能。

例如，我们在 2026 年 12 月 19 日读到的左膝数据，按新工具的格式显示如下。

```text
ID=23 raw=951 angle=+96.42 deg torque=0
```

- **ID** 是舵机编号。左右按小鸭子自己的方向判断。面对它时，它的左腿在你右手边。
- **raw** 是编码器刻度。板上这套 HD-1910 配置用 `180 − raw × 360 / 4096` 换算角度，2048 对应 0°。膝盖弯着时读到 96° 很有可能只是当前姿势。要判断零位，先把关节放到已知的机械参考位置。
- **torque=0** 表示这次读取时舵机扭矩关闭。任何一项非零都先停下，别硬扳关节。
- **INVALID** 表示反馈超出 0–4095。先检查折叠姿势、机械限位和通信。不要对数值取余，也不要用重新写零掩盖异常。

### 3. 一次只摆一组

先支撑躯干，确认扭矩关闭。下面的姿势用于初步对照。写入前还要核对自己这台机器的装配标记或校准夹具。若无法确认机械零位，就停在读数这一步。策略控制下的站姿可能屈膝，不能直接拿来定零。

| 顺序 | 编号与部位 | 怎么摆、怎么看 |
|---|---|---|
| 左腿 | 20 髋旋转、21 髋侧摆、22 髋俯仰、23 膝、24 踝 | 从正面看腿自然向下，脚尖朝前。从侧面看大腿和小腿对齐，脚底水平。不要顶住限位。 |
| 右腿 | 10 髋旋转、11 髋侧摆、12 髋俯仰、13 膝、14 踝 | 换到右腿，按同样的方法核对。左右关节的读数符号可能不同。 |
| 头颈 | 30 颈俯仰、31 头俯仰、32 头旋转、33 头侧倾 | 先固定脖子，再让头平视正前方，两眼等高。留意有没有用抬头抵消低头的脖子。 |
| 嘴巴 | 34 开合 | 单独读取，不随头颈写零。IMU 桥接模块 200 也不参与舵机校准。 |

下面每次只选当前组的一行，固定姿势后连续读两次。先检查编号是否对应、两次读数是否稳定。读数一直变化时先改善固定方式。

```bash
/usr/bin/python3 ~/hd1910_zero.py left
/usr/bin/python3 ~/hd1910_zero.py right
/usr/bin/python3 ~/hd1910_zero.py head
/usr/bin/python3 ~/hd1910_zero.py mouth
```

### 4. 确认存在偏差后，再写入并复核

**这一步会永久改变舵机的零位。** 以下用左膝举例。只有在确认 ID 23 的机械零位、固定好姿势并保存原始数据后，才执行第一行。工具会要求手动输入 `ZERO 23`，输入其他内容会取消。第二行重新读取整条左腿。

```bash
/usr/bin/python3 ~/hd1910_zero.py left --ids 23 --write-zero
/usr/bin/python3 ~/hd1910_zero.py left
```

其他关节沿用同一写法，例如右膝用 `right --ids 13`，头部旋转用 `head --ids 32`。多个编号用空格分隔。**省略 `--ids` 会选中整组**，只有每个关节都已对齐并固定时才适合整组写入。工具禁止对 `all` 和 `mouth` 写零。

工具发送 FT-HLS 中位校准指令 `0x0B`，逐个检查应答，再复读所选关节。保持姿势直到看到 `VERIFIED`。脚本检查扭矩关闭、位置距 2048 不超过 16 个刻度（约 1.41°）。这是脚本的复核容差，机械对齐仍要靠实际装配确认。

如果中途报错，前面几个关节可能已经写入。打开本次 `BACKUP` 对应的 JSON，查看 `before`、`changes` 和 `after`。遇到 `pending` 先重新读取该关节，不要盲目重跑整组。若提示锁被占用，等电量监测等程序释放串口再试。若提示权限不足，核对 `id` 中的用户组和串口所属组。

### 我们的实机进展

12 月 12 日，在有人托住躯干的测试中，官方行走策略运行了约 1 秒，前进指令为 0.08 m/s。随后落地测试在起身约 0.63 秒时因机身前倾触发保护，尚未进入向前行走阶段。前倾原因仍待排查。

<a id="leg-check"></a>

### 2026 年 12 月 19 日 · 松开再摆正，读数还能回到零吗？

这次先备份了 15 个舵机的读数，再分别给左腿和右腿写入中位。两次写入都收到了五个舵机的应答。我们用的是板上已有的 `calibrate_legs.py`，分别指定 ID 20–24 和 10–14。上面的仓库工具是从板上脚本整理出的分组版本，已做模拟检查，实机写入仍待验证。

**先看左脚踝。** 刚写完时，ID 24 读到 +0.18°。松开后再用手把脚掌和小腿摆成直角，两轮共 6 次读数却落在 −13.01° 到 −12.83°。准备单独写零时，读数又变成了 −10.02°，超出了当次写入前设定的姿势变化范围，程序在写入前退出。

后来我们托住躯干，把大腿、膝盖和脚掌一起固定。最后 12 次采样中，左脚踝回到了 **−1.49° 到 −1.32°**。两次摆放之间没有给左脚踝重新写零。遇到类似情况，先检查整条腿的姿势，再决定是否调整偏移量。单次读数稳定，只能说明那一刻关节动得少。

| 关节 | 左腿写入后立即复读 | 左腿重新固定后最后 12 次 | 右腿写入后立即复读 | 右腿保持固定后 12 次 |
|---|---:|---:|---:|---:|
| 髋旋转 | 0.00° | −2.37° | 0.00° | 0.00° |
| 髋侧摆 | −0.09° | +2.29° | 0.00° | 0.00° |
| 髋俯仰 | 0.00° | +1.85° | 0.00° | 0.00° |
| 膝盖 | +0.79° | −0.44° | 0.00° | 0.00° |
| 脚踝 | +0.18° | −1.49° 至 −1.32° | 0.00° | 0.00° |

右腿复读时一直保持固定，左腿经历了松开和重新摆放。因此这张表不能用来判断哪条腿校得更准。左髋三个方向仍有约 2° 的偏差，脚踝读数也跨过了脚本的 16 刻度容差边界。保留本次结果，后续用装配标记或夹具核对机械零位，再做重复摆放测试。

**自己查数据**　打开 [关节读数表](runs/2026-12-19-leg-calibration/readings.csv)，筛选 `id=24`，对比文件名中带 `064015Z`、`064019Z` 和 `064600Z` 的记录。时间按 UTC 标注，`sample` 是该文件内的采样序号。表中共 668 条单关节读数，来自 23 份快照。写入过程另存为 [左腿回执](runs/2026-12-19-leg-calibration/20261219T063816Z-leg-midpoint-write.json) 和 [右腿回执](runs/2026-12-19-leg-calibration/20261219T064428Z-leg-midpoint-write.json)。其中 `offset_raw` 属于这台机器，别复制到另一台舵机上。

在仓库根目录用 Python 3 复算左脚踝。工具只读 CSV，按快照打印样本数、最小值、中位数和最大值（度），避免把不同摆放姿势混在一起。

~~~sh
python3 scripts/summarize_readings.py runs/2026-12-19-leg-calibration/readings.csv --id 24
~~~


<a id="head-check"></a>

### 2026 年 12 月 19 日 · 头朝前时，哪些关节需要校准？

先托住躯干，把脖子摆直，再让头平视前方、两眼等高。颈部和头部都能改变视线方向，所以要分别检查两个关节。这里以操作者确认的固定姿势为参考，尚未用夹具核实机械零位。

| 关节 | 写入前 | 写入后独立读取 12 次 |
|---|---:|---:|
| 30 颈俯仰 | −31.38° | 0.00° |
| 31 头俯仰 | −40.43° | −0.09° 至 0.00° |

本次板上脚本只选择了 `c.IDS = [30, 31]`。写入前连续采样 12 次，检查扭矩关闭、组内每个关节的波动不超过 5 个刻度、与上轮参考读数相差不超过 16 个刻度。其余三个关节只读，最后一次头部旋转为 −1.14°，侧倾为 +0.35°，嘴巴为 −0.53°。

查看 [300 条采样](runs/2026-12-19-head-calibration/readings.csv) 和 [头颈写入回执](runs/2026-12-19-head-calibration/20261219T064912Z-head-midpoint-write.json)。板上旧脚本生成的文件名含 `leg`，归档时改为 `head`，回执内容保持原样。固定时回零通过，松开后重新摆放的重复性还需验证。

本次未启动行走策略。**独立落地行走仍待验证。** 接下来的录像均来自 MuJoCo 仿真。

## 仿真录像

先看一次直行。下面三只虚拟小鸭子都接到每秒向前 20 厘米的指令。左边只练过 5 轮，很快向前摔；中间练过 300 轮，能迈步却会走偏；右边使用 JoyandAI 的行走权重。点击动图可以看完整对照。

[返回顶部看三组直行对照](#home)

后来我们把实验扩展到八个动作，每个动作单独练。沿同一行从左往右看，可以比较同一套策略更新 100、1000、10000 次时的表现。每格都是一次实际回放，点击动图可看原始 MP4。

| 平地动作 | 100 次 PPO 更新 | 1000 次 PPO 更新 | 10000 次 PPO 更新 | 公开参考权重 |
|---|---|---|---|---|
| 倒地起身 | [![standup-100 · 面朝下起身 · 6 秒](runs/2026-11-30-flat-skills/standup-100.gif)](runs/2026-11-30-flat-skills/standup-100.mp4) | [![standup-1000 · 面朝下起身 · 6 秒](runs/2026-11-30-flat-skills/standup-1000.gif)](runs/2026-11-30-flat-skills/standup-1000.mp4) | [![standup-10000 · 回放 · 6 秒](runs/2026-11-30-flat-skills/standup-10000.gif)](runs/2026-11-30-flat-skills/standup-10000.mp4) | [![DuckBuddy · HD-1910 起身在 OpenMD 中的回放](runs/community-duckbuddy-da1db35/standup/update_community.gif)](runs/community-duckbuddy-da1db35/standup/update_community.mp4) |
| 坐下与站起 | [![sitstand-100 · 回放 · 8.04 秒](runs/2026-11-30-flat-skills/sitstand-100.gif)](runs/2026-11-30-flat-skills/sitstand-100.mp4) | [![sitstand-1000 · 回放 · 8.04 秒](runs/2026-11-30-flat-skills/sitstand-1000.gif)](runs/2026-11-30-flat-skills/sitstand-1000.mp4) | [![sitstand-10000 · 回放 · 8.04 秒](runs/2026-11-30-flat-skills/sitstand-10000.gif)](runs/2026-11-30-flat-skills/sitstand-10000.mp4) | [![官方坐下与站起回放](runs/official-b68c608/sitstand.gif)](runs/official-b68c608/sitstand.mp4) |
| 平地行走 | [![walk-100 · 回放 · 1.8 秒](runs/2026-11-30-flat-skills/walk-100.gif)](runs/2026-11-30-flat-skills/walk-100.mp4) | [![walk-1000 · 回放 · 8.04 秒](runs/2026-11-30-flat-skills/walk-1000.gif)](runs/2026-11-30-flat-skills/walk-1000.mp4) | [![walk-10000 · 回放 · 8.04 秒](runs/2026-11-30-flat-skills/walk-10000.gif)](runs/2026-11-30-flat-skills/walk-10000.mp4) | [![官方平地行走回放](runs/official-b68c608/walk.gif)](runs/official-b68c608/walk.mp4) |
| 地面拾取 | [![groundpick-100 · 回放 · 0.24 秒](runs/2026-11-30-flat-skills/groundpick-100.gif)](runs/2026-11-30-flat-skills/groundpick-100.mp4) | [![groundpick-1000 · 回放 · 8.04 秒](runs/2026-11-30-flat-skills/groundpick-1000.gif)](runs/2026-11-30-flat-skills/groundpick-1000.mp4) | [![地面拾取 · 10000 次更新 · 8.04 秒](runs/2026-11-30-flat-skills/groundpick-10000.gif)](runs/2026-11-30-flat-skills/groundpick-10000.mp4) | [![官方地面拾取回放](runs/official-b68c608/groundpick.gif)](runs/official-b68c608/groundpick.mp4) |
| 右脚踢球 | [![右脚踢球 · 100 次更新 · 5 秒](runs/2026-11-30-flat-skills/rightkick-100.gif)](runs/2026-11-30-flat-skills/rightkick-100.mp4) | [![右脚踢球 · 1000 次更新 · 5 秒](runs/2026-11-30-flat-skills/rightkick-1000.gif)](runs/2026-11-30-flat-skills/rightkick-1000.mp4) | [![右脚踢球 · 10000 次更新 · 5 秒](runs/2026-11-30-flat-skills/rightkick-10000.gif)](runs/2026-11-30-flat-skills/rightkick-10000.mp4) | [![官方右脚踢球回放](runs/official-b68c608/rightkick.gif)](runs/official-b68c608/rightkick.mp4) |
| 左脚踢球 | [![左脚踢球 · 100 次更新 · 5 秒](runs/2026-11-30-flat-skills/leftkick-100.gif)](runs/2026-11-30-flat-skills/leftkick-100.mp4) | [![左脚踢球 · 1000 次更新 · 5 秒](runs/2026-11-30-flat-skills/leftkick-1000.gif)](runs/2026-11-30-flat-skills/leftkick-1000.mp4) | [![左脚踢球 · 10000 次更新 · 5 秒](runs/2026-11-30-flat-skills/leftkick-10000.gif)](runs/2026-11-30-flat-skills/leftkick-10000.mp4) | [![Pollen Robotics · 原版左踢（跨机型）在 OpenMD 中的回放](runs/community-duckbuddy-da1db35/leftkick/update_community.gif)](runs/community-duckbuddy-da1db35/leftkick/update_community.mp4) |
| 前滚翻 | [![前滚翻 · 100 次更新 · 5 秒](runs/2026-11-30-flat-skills/roulade-100.gif)](runs/2026-11-30-flat-skills/roulade-100.mp4) | [![前滚翻 · 1000 次更新 · 5 秒](runs/2026-11-30-flat-skills/roulade-1000.gif)](runs/2026-11-30-flat-skills/roulade-1000.mp4) | [![前滚翻 · 10000 次更新 · 5 秒](runs/2026-11-30-flat-skills/roulade-10000.gif)](runs/2026-11-30-flat-skills/roulade-10000.mp4) | [![官方前滚翻回放](runs/official-b68c608/roulade.gif)](runs/official-b68c608/roulade.mp4) |
| 行走与跌倒恢复 | [![行走与跌倒恢复 · 100 次更新 · 8.04 秒](runs/2026-11-30-flat-skills/velstand-100.gif)](runs/2026-11-30-flat-skills/velstand-100.mp4) | [![行走与跌倒恢复 · 1000 次更新 · 8.04 秒](runs/2026-11-30-flat-skills/velstand-1000.gif)](runs/2026-11-30-flat-skills/velstand-1000.mp4) | [![行走与跌倒恢复 · 10000 次更新 · 8.04 秒](runs/2026-11-30-flat-skills/velstand-10000.gif)](runs/2026-11-30-flat-skills/velstand-10000.mp4) | [![官方行走与跌倒恢复回放](runs/official-b68c608/velstand.gif)](runs/official-b68c608/velstand.mp4) |

最后一列有六项使用 JoyandAI 的官方 ONNX，另外两项的来源见表下说明。所有录像都在本项目对应的 OpenMD 任务里以 seed 42 运行。点击动图可看完整录像。官方的 `OpenMD_stand.onnx` 对应「行走与跌倒恢复」；独立倒地起身和左脚踢球在这个版本中没有单独发布。六个官方文件已按 JoyandAI 清单核对 SHA-256。[官方模型清单](https://github.com/JoyandAI/OpenMicroDuck/blob/b68c608e65d55a064b5d9e27f97d84e905862bdc/policies/OpenMD_policy_settings_20261028.json)

**另外两份权重从哪里来？** 倒地起身使用 DuckBuddy 为 HD-1910 训练的 `hd1910_stand_noise10_9997.onnx`，在这段 6 秒回放中，小鸭子从面朝下撑起，随后用双脚站住。左脚踢球使用 Pollen Robotics 的原版 MicroDuck 策略 `ball_kick_left.onnx`；DuckBuddy 保存的副本与 Pollen 模型库中的文件哈希一致。这段 5 秒的跨机型回放中，可以看到球从脚边被踢出，鸭子随后重新站稳。[DuckBuddy 起身策略](https://github.com/Animan-AI/DuckBuddy/blob/da1db3534453afff48f71e873f96bfd28c4a420d/training/policies/README.md) · [左踢来源记录](https://github.com/Animan-AI/DuckBuddy/blob/da1db3534453afff48f71e873f96bfd28c4a420d/policies/README.md#provenance) · [Pollen 原始权重](https://huggingface.co/pollen-robotics/microduck-policies/blob/236d1835b03ac7b45d962efbf2fe3a6940206112/ball_kick_left.onnx)

**看坐站时，可以留意它到底站了多高。** 在第 10000 轮权重的一次回放中，收到站立指令后，机身从约 6.8 厘米升到 9.5 厘米，低于 11.5 厘米的参考高度；随后收到坐下指令，降到约 6.3 厘米，接近 6.0 厘米的坐姿目标。续训到 15000 轮后，我们用相同的种子又录了一次，供两次对照。[15000 轮带高度标注的录像与续训命令](#sitstand-extra)

想自己切换权重看，可以在实验室网络里打开实时仿真看板，先选策略类型，再选该动作的 ONNX 文件。[实时仿真看板](http://127.0.0.1:18760/) · [使用说明](#skills-4)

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

八种平地动作的训练命令、权重编号和评估方法见[多动作训练指南](#skills)。

</details>

<a id="lessons-1"></a>
<a id="lessons"></a>
<a id="lessons-2"></a>

## 小鸭子怎么从摔倒中学会迈步？

第一次实验只有 5 次 PPO 更新。第一段回放里，小鸭子虽然向前移动了约 14 厘米，却在 1.06 秒时向前栽倒。这个例子也说明了为什么要仔细设计评分规则：摔出去也能产生向前的位移。[三次跌倒录像](runs/2026-11-28-a100-smoke/replay/openmd-smoke.mp4) · [原始记录](runs/2026-11-28-a100-smoke/replay/results.json)

PPO（近端策略优化）让许多只虚拟小鸭子一起试动作，用它们刚刚走过的经历改进同一套策略。以行走任务为例，一轮训练分四步。

1. **看。** 每隔 0.02 秒仿真时间，策略网络（actor）读取 61 个数，包括姿态相关信息、关节状态、上一步动作和当前指令。
2. **动。** 策略给出 14 个关节动作。MuJoCo Warp 根据质量、接触、摩擦和 HD-1910 的执行器模型推进虚拟身体，得到下一步状态。
3. **评分。** 任务会检查速度跟踪、身体是否直立、动作变化是否过猛等。另一个网络（critic）估计从当前姿势出发通常能积累多少回报。例如，一步迈得很远，紧接着却摔倒，后面几步的结果也会影响对此动作的评价。
4. **学。** PPO 根据动作表现比预期好多少来更新策略，使表现较好的动作在类似状态下更可能出现。它用裁剪目标约束更新幅度。多个虚拟环境共享同一个策略，采完一批再一起更新。

**算一算。** 第一次实验有 64 个环境，每个环境每轮走 24 步，每轮共 1,536 步；5 轮共 7,680 步。扩大到 1,024 个环境后，300 轮共 7,372,800 步。在[配置](runs/2026-11-28-a100-300/params/agent.yaml)中找到 `num_steps_per_env`，再到[日志](runs/2026-11-28-a100-300/train.log)末尾核对 `Total steps`。

**代码从哪里来？** JoyandAI 的训练工程选择小鸭子模型、任务和奖励，MJLab 组织仿真，RSL-RL 执行 PPO 更新。实验室编写启动、归档和回放工具。想读论文可以先看第 3 节的图 1 理解裁剪，再用第 5 节 Algorithm 1 对照上面四步。[上游训练配置](https://github.com/JoyandAI/microduck_rl/blob/c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77/src/mjlab_microduck/tasks/openmd_env_cfg.py) · [PPO 原论文](https://arxiv.org/pdf/1707.06347)

<a id="rewards"></a>

## 小鸭子走路，究竟怎样打分？

给小鸭子下一个指令：“每秒向前走 20 厘米，别横移，也别转弯。”如果它边走边向右拐，训练程序能察觉**此刻正在转弯**；如果它已经拐偏、随后沿新方向笔直向前，速度跟踪这两项又可以拿满分。俯视图能清楚显示它离起跑线越来越远，但本次配方中，**到起始直线的距离和相对起始朝向的累计偏角都没有直接计分项**。[实际奖励配置](runs/2026-11-28-a100-300/params/env.yaml#L1609) · [俯视轨迹与终点分布](#walk300-4)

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

<a id="evaluation"></a>
<a id="lessons-4"></a>

## 学会了多少？把三套权重放在同一条起跑线上

录像里能看出哪一步摔倒。要看能否持续走直，我们把观察时间延长到 10 秒，在 32 个仿真环境里重复给出同一条直行指令。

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

<a id="home-1"></a>
<a id="walk300-4"></a>

### 从俯视图读懂偏航和侧移

![同起点同朝向的逐帧机身轨迹](runs/2026-11-28-a100-300/walking-paths.png)

每幅图叠加一个试验的三套权重，第一幅与并排视频对应。用每次初始机身位置作原点，初始朝向作正前方，向左为正；横纵坐标均为米且等比例。曲线来自 50 Hz 的 MuJoCo 自由基座位置，箭头来自同帧机身四元数的水平朝向。叉号是跌倒终止，空心圆是走满 4 秒。曲线包含身体随步态的摆动。

第三次试验的 300 轮策略在 2 秒时前进约 26 厘米、向右偏约 12 厘米，机身朝向当时仅向右转约 3°；到 4 秒，前进约 51 厘米、右偏约 25 厘米，朝向右转约 21°。位置记录的是此前各步累积的位移，朝向描述的是这一帧的姿态，两者可以不同。前两次蓝线的侧移较小，末端朝向甚至向左，说明偏移的方向和幅度会随试验变化。轨迹可以定位失稳或偏移何时出现；要进一步判断某只脚是否打滑或某个关节是否引起偏移，还需要接触与关节时序证据。

![独立的 32 环境测试，三套权重各自的终点分布](runs/2026-11-28-a100-300/walking-endpoints.png)

第二张图使用另一组 10 秒评估，每个点代表一个环境。提前终止的标记画在上游评估器最后一次有效测量的位置。这组 JSON 只保存汇总位移和航向，因此只画终点。300 轮组的 32 次均走满 10 秒，绝对横向位移中位数约 **0.72 米**，累计航向变化绝对值中位数约 **101°**；官方组分别约 **0.38 米**和 **32°**。两组存活数相同，方向控制的差别在俯视图上更容易看到。

复画时在仓库根目录运行 `python runs/2026-11-28-a100-300/plot_paths.py`，需要 NumPy 与 Matplotlib。脚本逐条核对 9 条回放轨迹的时长和前进位移。[逐帧姿态](runs/2026-11-28-a100-300/gallery/) · [绘图脚本](runs/2026-11-28-a100-300/plot_paths.py) · [5 轮终点](runs/2026-11-28-a100-300/eval-5.json) · [300 轮终点](runs/2026-11-28-a100-300/eval-300.json) · [官方终点](runs/2026-11-28-a100-300/eval-official.json)

<a id="home-2"></a>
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

<a id="environment"></a>

## 自己跑一次：先配好仿真环境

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

### 选定自己的工作目录

在 **GPU 服务器** 上进入你克隆的本仓库，执行下面这行。后续命令中的 `OPENMD_ROOT` 都指向这个目录；换一个终端后，在仓库中重新执行即可。

```bash
export OPENMD_ROOT="$(git rev-parse --show-toplevel)"
```

如果已有训练环境，执行 `"$OPENMD_ROOT/microduck_rl/.venv/bin/python" --version` 检查解释器，然后跳到[5 轮训练](#lessons-3)。

<a id="environment-3"></a>

### 首次安装

先执行 `uname -m`、`nvidia-smi` 和 `df -h .`，确认 CPU 架构、获分配的 GPU 和目录余量。以下命令从可写目录执行，使用上游仓库的固定提交、系统 Python 3.12 和项目专用缓存。先用 `uv --version` 确认 uv 已安装。

```bash
cd "$OPENMD_ROOT"
git clone --single-branch --branch openmd-training https://github.com/JoyandAI/microduck_rl.git
cd "$OPENMD_ROOT/microduck_rl"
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
cd "$OPENMD_ROOT/microduck_rl"
export CUDA_VISIBLE_DEVICES=0
.venv/bin/python -c 'import torch; print(torch.__version__, torch.version.cuda, torch.cuda.get_device_name(0), torch.ones(1, device="cuda"))'
.venv/bin/python scripts/check_openmd_training.py --registered-task Mjlab-Velocity-Flat-Backlash-OpenMD
```

本次安装中 `uv pip check` 通过，任务预检识别出 HD-1910 m6，行走任务绑定 `get_openmd_walk_backlash_spec`。完成预检后，可接着运行[5 轮冒烟测试](#lessons-3)。[原始预检输出](runs/2026-11-28-a100-smoke/task-check.txt)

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

<a id="lessons-3"></a>

### 先用 5 次更新跑通训练和导出

实验室 A100 服务器已配好训练环境。登录后可直接执行下方代码块；若是首次搭建，先按[环境配置与安装指南](#environment)安装并验证依赖。

下面是 5 轮实验的核心训练调用；完整脚本还记录 GPU 占用、起止时间和退出码。[实际启动脚本](runs/2026-11-28-a100-smoke/train.sh)

```bash
cd "$OPENMD_ROOT/microduck_rl"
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

可以用[权重校验脚本](runs/2026-11-28-a100-smoke/validate.py)复查这些数值。完成以上验收后，下一步是让策略在仿真里实际控制小鸭子。每一步都把动作执行后的**新状态**送回同一策略，这叫闭环回放。[闭环回放实现](runs/2026-11-28-a100-smoke/replay/simulate.py) · [扩大至 300 轮的实际命令](runs/2026-11-28-a100-300/train.sh)

<a id="skills"></a>

## 从一次冒烟测试扩展到八个动作

本批次使用 JoyandAI 的 `openmd-training` 分支，提交为 `c85b80c2044a3d843ebbfcb6ad1c1be0c5772b77`。每个动作单独训练一套策略。训练队列包含起身、坐站、带传动间隙的行走、地面拾取、右脚踢球、左脚踢球、前滚翻，以及带传动间隙的行走与起身联合任务。联合任务的模仿学习采用同批起身、行走任务的最终 checkpoint 作为两位教师。

<a id="skills-1"></a>

### 启动一次完整队列

服务器上的训练环境见 [环境配置](#environment)。仓库的 `scripts/train_flat_skills.py` 应位于下列项目根目录的 scripts 子目录。先检查 GPU 和磁盘，确认 GPU 0 可用；已经启动队列时使用下一节的查看命令。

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

训练队列和参数都可以直接在脚本里查看。[八动作训练脚本](scripts/train_flat_skills.py)

<a id="sitstand-extra"></a>

### 把坐站续训到 15000 轮

这次续训以 `sitstand/model_9999.pt` 为起点，在物理 GPU 1 上继续同一任务，1024 个环境、seed 42，追加 5000 次 PPO 更新。训练日志使用从零开始的编号 10000 至 14999。最终录像显示 STAND/SIT 指令和机身高度。[续训代码](scripts/resume_sitstand.py) · [录像代码](scripts/render_flat_skill.py)

这段 15000 轮的回放从 6.8 厘米开始。站立指令（STAND）下，第 2 秒和第 4 秒的机身高度都为 9.3 厘米，仍低于 11.5 厘米的参考高度。坐下指令（SIT）下，第 7.92 秒降到了 6.5 厘米。点击动图可在原始录像左上角核对指令、时间和高度。

[![坐下与站起 · 15000 次更新 · 8.04 秒](runs/2026-11-30-flat-skills/sitstand-15000.gif)](runs/2026-11-30-flat-skills/sitstand-15000.mp4)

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

<a id="skills-3"></a>

### 怎么看动作有没有学会

用相同的初始姿势和指令比较三个阶段，再换一组随机初始条件复测。起身看不同倒地朝向的起身成功率和起身后保持站立的时间；坐站看两种指令的成功率；行走看速度误差、横向偏移和摔倒率；联合任务同时看行走和跌倒恢复。踢球看命中率与球沿目标方向的位移；拾取看拾取成功率；前滚翻看是否完成整圈且恢复平衡。TensorBoard 的平均回报和 loss 用来解释学习过程，动作质量要从对应任务的回放和数值评估确认。

<a id="skills-4"></a>

### 在网页里看同一动作的三个阶段

在已建立端口转发的电脑上打开[实时仿真看板](http://127.0.0.1:18760/)。先选“策略类型”，再选“权重文件”。例如选“倒地起身”和 `update_10000.onnx`，主画面里的小鸭子会从面朝下开始尝试起身。右侧会显示当前回合、控制步和仿真时间。点击“从头运行”可用相同的初始随机种子 42 再看一次。

每一步，服务器把小鸭子的当前观测交给所选 ONNX，用它输出的动作推进一次 MuJoCo 仿真，再把新姿态送到网页。一个回合结束后会自动开始下一回合。切换权重会重新初始化仿真，新导出的阶段权重会自动出现在对应动作下。所有连接到同一看板的人共享当前选择和场景。

README 表格中的视频供离线对照。要归档各阶段的录像，可在项目根目录启动录像队列。

```bash
cd "$OPENMD_ROOT"
systemd-run --user --unit=openmd-flat-replay-10000 \
  /bin/bash "$PWD/scripts/render_flat_queue.sh"
```

[录像队列](scripts/render_flat_queue.sh) · [MuJoCo 录像脚本](scripts/render_flat_skill.py) · [实时看板代码](services/policy-gallery/viewer.py)
