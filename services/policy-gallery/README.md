# OpenMicroDuck 权重回放服务

训练项目使用 JoyandAI/microduck_rl 的 openmd-training 分支。训练入口、HD-1910 m6 模型、任务、奖励和 PPO 配方来自该分支及其依赖。本目录负责权重发现、固定指令仿真和三维展示。

JoyandAI 官方行走参考权重来自 [OpenMicroDuck 固定版本](https://github.com/JoyandAI/OpenMicroDuck/tree/b68c608e65d55a064b5d9e27f97d84e905862bdc/policies)，SHA-256 已与官方 settings JSON 核对。

网页的“训练权重”选择一次已保存的 ONNX，“试验”选择这套权重的一条轨迹。取消循环播放后可逐控制步查看。三个试验与最早的 5 轮回放一致，每次最多 4 秒，前进指令 0.20 m/s，侧向、偏航、头身指令固定为零。模型若触发跌倒判据，最后一帧保留终止姿态。4 秒内的机身位移包含倾倒产生的位移。每个 checkpoint 的结果只覆盖这个测试条件。

## 目录和自动发现

服务器的 /home/students/user/myf/OpenMicroDuck-Lab/gallery 存放本目录的 Python 程序。训练环境在同级 microduck_rl，原始回放模型在 replay-smoke/scene.mjb。import_policies.py 检查训练器自动输出的 logs/rsl_rl/openmd_velocity/<run>/*.onnx、对应 model_<i>.pt 及 params/env.yaml，只处理 OpenMD 带回差的行走场景。训练器会覆盖同一 run 的 ONNX 文件；扫描捕获到的稳定版本会连同 SHA-256、轮数和原始文件在 catalog 中独立留存。已被覆盖且未曾被扫描到的中间版本，可以从其 PT 用上游导出脚本另行导出。网页展示轮数为 checkpoint 编号加一。

扫描任务在上次任务结束后约 30 秒执行，使用物理 GPU 1 做闭环仿真。发布完成后网页约 5 秒内更新候选项。发布采用临时目录加原子重命名，前端只读取已完成的目录。相机可自由旋转，播放读取预先记录的 qpos。

## 服务与恢复

服务端用户级 systemd 管理 openmd-gallery.service（端口 18760）、openmd-policy-import.timer 和 openmd-gallery-health.timer。linger 使服务可在该用户退出后运行，并随服务器启动。网页进程异常退出后约 4 秒重启；健康检查每分钟检测 HTTP，两次失败后重启服务。服务器网络或供电中断期间页面不可用。Mac 用户级 launchd 管理 lab.openmd.gallery-forward，恢复通往 127.0.0.1:18760 的 SSH 转发。登录 Mac 并连接实验室网络后，可打开 http://127.0.0.1:18760/ 。专用转发密钥和主机配置仅在设备上保存。

~~~bash
systemctl --user status openmd-gallery.service
systemctl --user list-timers 'openmd-*'
journalctl --user -u openmd-policy-import -n 40
~~~

新一批八种平地动作的分阶段录像在网页“八个动作 · 分阶段仿真录像”中单独选择。可选节点为 100、1000 和 10000 次 PPO 更新。训练器写出 ONNX 后，录像队列在对应的任务环境中回放并发布 MP4，网页每五秒刷新一次列表。[启动命令和评估条件](../../docs/flat-skills.md)
