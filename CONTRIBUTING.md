# 参与 OpenMicroDuck Lab

[中文首页](README.md) · [English overview](README.en.md)

## 可以从哪开始

- 有浏览器就能核对中英文说明中的数值、链接与图例。欢迎附上原始 JSON 的字段名。
- 有 Python 环境可以为口令匹配或 CSV 解析补充一组失败样例。请使用合成数据，避免提交个人录音。
- 有仿真环境可以复现一段轨迹。记录任务名、上游提交、策略来源、随机种子、环境数、指令和时长。
- 报告硬件现象时写清板卡、固件、支撑状态、预期与实测。无需为提问重新执行写零、起身或跌倒动作。

## 提交前

在仓库根目录运行以下离线检查。只需 Python 3 标准库，建议使用 Linux 或 macOS 上的 Python 3.12。

~~~sh
python3 -m unittest discover -s tests -v
python3 scripts/check_docs.py
git diff --check
git diff --cached --check
~~~

文档检查覆盖根目录及 docs 中常见的行内本地链接和锚点。外部链接、视频播放和图表渲染需单独确认。板端 check_duck_fake.py 依赖专用环境，无需为文档修改运行它。

## 发起 Pull Request

每次聚焦一个独立问题，写清复现步骤、变化和未验证范围。保留原始归档，新结果放到独立目录。引用外部模型时注明来源、版本、使用条件和校验值。公开前检查文件与提交历史中的密钥、主机地址、原始音视频和设备身份信息。

## Contributing in English

English issues and pull requests are welcome. Include the revision, minimal steps, expected outcome and observations. Label the evidence as offline, simulated, supported hardware or ground trial. Run the commands above and list anything you could not verify. Remove credentials and personal data before sharing logs.
