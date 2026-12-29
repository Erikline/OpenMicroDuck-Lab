[课程目录](../README.md)　·　[实机 B　用归档数据复核零位 →](calibration.md)

# 实机 A　从主板连接到关节读数

这条路线独立于 GPU 训练。先对照[硬件清单](hardware.md)，再按终端位置执行。第一次操作到保存只读快照即可。

<a id="hardware"></a>

## 让 Radxa 找到舵机

还没有本地副本时，先在 Mac 终端运行以下两行。后续新开终端时，记得重新进入这个目录。

~~~sh
git clone https://github.com/Erikline/OpenMicroDuck-Lab.git
cd OpenMicroDuck-Lab
~~~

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

脚本以 1000000 bps 向 ID 0–253 发送 FT-HLS PING。我们收到 **16 个响应**：右腿 10–14、左腿 20–24、头颈和嘴部 30–34，另有 IMU 桥接模块 200。这里验证的是总线收发。编码器读数、IMU 数据质量和关节运动还需要另外验证。[只读扫描脚本](../scripts/scan_hd1910.py)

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

在 **Mac** 新开一个终端，进入这个仓库的根目录。运行第一行后输入主板 IP 并回车。下面用的是仓库里的 [分组校准工具](../scripts/hd1910_zero.py)，无需主板上原有的实验脚本。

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

> **第一次检查到这里就可以结束。** 保留快照，确认关节编号、读数和扭矩状态。先读[重新摆位案例](calibration.md)，再判断是否需要写入。

<details>
<summary>进阶操作 · 已确认机械参考位置后才展开写零步骤</summary>

### 4. 确认存在偏差后，再写入并复核

**这一步会永久改变舵机的零位。** 以下用左膝举例。只有在确认 ID 23 的机械零位、固定好姿势并保存原始数据后，才执行第一行。工具会要求手动输入 `ZERO 23`，输入其他内容会取消。第二行重新读取整条左腿。

```bash
/usr/bin/python3 ~/hd1910_zero.py left --ids 23 --write-zero
/usr/bin/python3 ~/hd1910_zero.py left
```

其他关节沿用同一写法，例如右膝用 `right --ids 13`，头部旋转用 `head --ids 32`。多个编号用空格分隔。**省略 `--ids` 会选中整组**，只有每个关节都已对齐并固定时才适合整组写入。工具禁止对 `all` 和 `mouth` 写零。

工具发送 FT-HLS 中位校准指令 `0x0B`，逐个检查应答，再复读所选关节。保持姿势直到看到 `VERIFIED`。脚本检查扭矩关闭、位置距 2048 不超过 16 个刻度（约 1.41°）。这是脚本的复核容差，机械对齐仍要靠实际装配确认。

如果中途报错，前面几个关节可能已经写入。打开本次 `BACKUP` 对应的 JSON，查看 `before`、`changes` 和 `after`。遇到 `pending` 先重新读取该关节，不要盲目重跑整组。若提示锁被占用，等电量监测等程序释放串口再试。若提示权限不足，核对 `id` 中的用户组和串口所属组。

</details>

### 我们的实机进展

12 月 12 日，在有人托住躯干的测试中，官方行走策略运行了约 1 秒，前进指令为 0.08 m/s。随后落地测试在起身约 0.63 秒时因机身前倾触发保护，尚未进入向前行走阶段。前倾原因仍待排查。

---

如果同一个脚踝在两次摆放后读数不同，先别急着写入。下一篇用同一台机器的归档数据分析这个现象。

[课程目录](../README.md)　·　[实机 B　用归档数据复核零位 →](calibration.md)
