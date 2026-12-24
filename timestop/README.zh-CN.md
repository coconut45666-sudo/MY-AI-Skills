# TimeStop 时停

简体中文 · [English](README.md) · v2.0.0

**让 Agent 集中提问，等你答完再继续。** 选择题和填空题可以放在同一张表单里。你也可以随时中断工作，核对已完成的进度，再回到原对话继续。

<!-- downloads -->

| 语言 | 介绍 | 使用说明 | 安装包 |
| --- | --- | --- | --- |
| English | [README](README.md) | [User guide](GUIDE.md) | [Download ZIP](https://github.com/coconut45666-sudo/MY-AI-Skills/raw/refs/heads/main/timestop/downloads/timestop-en.zip) |
| 简体中文 | [中文介绍](README.zh-CN.md) | [使用说明](GUIDE.zh-CN.md) | [下载中文安装包](https://github.com/coconut45666-sudo/MY-AI-Skills/raw/refs/heads/main/timestop/downloads/timestop-zh-CN.zip) |

[SHA-256 校验值](downloads/SHA256SUMS.txt) · [测试与限制](docs/TESTING.zh-CN.md)

## 目录导航

- **安装** · [Codex](adapters/codex/README.zh-CN.md) · [Claude Code](adapters/claude-code/README.zh-CN.md) · [中英文安装包](downloads/)
- **使用** · [技能指令](SKILL.zh-CN.md) · [暂停与恢复](references/workflow.zh-CN.md)
- **开发与验证** · [接入说明](docs/INTEGRATION.zh-CN.md) · [源码](scripts/) · [测试](tests/) · [打包脚本](maintenance/build_package.py)

如果你克隆了仓库，可以在本目录运行 `python3 -B scripts/setup_codex.py --lang zh-CN` 启动中文 Codex 安装器。下载 ZIP 的 macOS 用户也可以使用包内的启动文件。

<!-- /downloads -->

只需安装一种语言。若要在已有 Codex 对话使用同步表单和暂停指令，请从[本地插件安装步骤](GUIDE.zh-CN.md)开始。只导入技能时，Agent 会以文字列题并结束本轮。

## 试一试

用 Agent 的技能管理器安装 `timestop` 文件夹，或把 [中文技能说明](SKILL.zh-CN.md)交给它。在已有的对话中发一条消息。

> 使用时停。写报告前先让我在 PDF、HTML 里选择格式，再问我标题。两个问题都答完才继续。不要创建文件。

支持同步表单时，会出现格式选项和标题输入框。只安装技能时，Agent 会在本轮最后一条消息中集中列出问题。在一条消息内分两行回答，例如 `1. PDF` 和 `2. 现场记录`。后续有问题时继续沿用这套方式。

## 按宿主能力选择

| 方式 | 等待时发生什么 | 能力边界 |
| --- | --- | --- |
| 只安装 Skill | 指导 Agent 用编号问题结束本轮。不用安装程序也能按文本流程使用。 | 没有强制拦截。部分回复、后台工作或自主续跑都可能触发新请求。 |
| 同步 MCP 表单 | 答齐全部必填项才返回有效结果。选择题和开放题可以放在一起。 | 控制不了其他并行调用、提前返回的宿主、取消或超时。 |
| Codex 本地插件 | 提供按对话生效的指令、手动停止记录、输入拦截和事件计数。 | 宿主没有交给本地钩子的弹窗、云端调度和已发出的生成都不受完整控制。 |
| [应用接入请求控制器](docs/INTEGRATION.zh-CN.md) | 只要有一项暂停条件未解除，就拦住经过它的新模型请求。 | 已经放行的请求和绕开控制器的路径仍可能运行。 |

要立即中断，请点宿主的**停止按钮**。回来后在原对话核实哪些操作已完成。Codex 适配器识别到明确的额度错误后，会拦住后续普通输入。重置后发送 `继续`。它不会购买额度、切换账号或在后台代发消息。

## 怎么确认是否真的停了

在一次受控的 335 秒表单等待中，本地测试服务收到的**新增请求是 0 次**。另一次取消操作触发了 1 次模型收尾。异步工具被拒绝后，模型也可以再次请求。结论只覆盖实际测过的路径。界面上的计时或静止画面都不足以判断 token 消耗。

[只读核查工具](GUIDE.zh-CN.md#核查本地对话)可以统计指定 Codex 会话里的用量记录，不能核算账单。本项目不保存云端模型的内部推理现场。

## 隐私和兼容性

基础技能是文本。可选的同步表单、钩子和请求控制器使用 Python 3.9 以上版本及标准库。表单程序不发起 HTTP 请求。钩子记录不含对话正文、回答或凭据。提交后的回答会交给当前 Agent。你主动交给请求控制器的检查点会在本机明文保存。

已在 macOS 上用真实 Codex 运行时和本机预设响应服务测试。其他操作系统和 [Claude Code 适配器](adapters/claude-code/README.zh-CN.md)仍需对应宿主实测。另见 [Codex 接入指南](adapters/codex/README.zh-CN.md) 和 [MIT 许可证](../LICENSE)。
