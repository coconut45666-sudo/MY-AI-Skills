# TimeStop 时停

**AI 等你回答时，不要继续发模型请求、浪费 token。**

<!-- downloads -->

[下载中文 ZIP](https://github.com/coconut45666-sudo/MY-AI-Skills/raw/refs/heads/main/timestop/downloads/timestop-zh-CN.zip) · [English](README.md) · [安装指南](GUIDE.zh-CN.md) · [SHA-256 校验值](downloads/SHA256SUMS.txt) · v2.0.0

![本地流程动图：时停一次问两题，缺少答案时可选的请求控制器拒绝放行，答齐后放行](docs/images/timestop-actions.zh-CN.gif)

动图重放[文字后备函数](scripts/questions.py)和可选的[应用请求控制器](scripts/gate.py)，**不是运行中智能体的录像**。等待期间可以拦住受支持路径上的*新*请求，但不能停止已发出的推理；光看等待时间也不能证明零 token 使用或零费用。控制器只能拦截经过它的请求；纯文字技能无法强制宿主暂停。[查看准确的文字输出](docs/images/fallback-output.zh-CN.svg)及[隔离 Codex 测试结果](docs/TESTING.zh-CN.md)。

<!-- /downloads -->

## 找一条空闲对话试试

**选一个语言包即可。** 只想用文字提问，就[导入技能文件夹](GUIDE.zh-CN.md#只安装通用技能)。想在已有的 Codex 对话里使用表单和暂停指令，就装[本地插件](adapters/codex/README.zh-CN.md)。

> 使用时停。设计相册前，让我在一张大图和网格之间选一种布局，再问我相册标题。两题都答完再继续，先不要创建文件。

文字模式下，AI 应该在本轮最后一条消息里写出 `【时停待答 2】`，然后列出两道编号题。用一条消息答完。

```text
1. 一张大图
2. 海边的傍晚
```

如果出现同步表单，试着把标题留空。工具应该等你补齐再返回。

**已经开工，想马上打断？** 点当前应用的**停止**按钮。回来先核实哪些操作已经完成，再在原对话中继续。单靠文字技能无法拦住已经发出的请求。

<details>
<summary><b>不同安装方式，到底能停住什么？</b></summary>

- **通用技能**让 AI 问完就结束本轮。只答一部分或应用自动续跑，都可能触发新请求。
- **同步 MCP 表单**等必填项齐全才返回结果。其他并行调用、取消和超时仍由应用处理。
- **[Codex 本地插件](adapters/codex/README.zh-CN.md)** 提供单个对话的暂停指令、输入检查和事件计数。它只能处理应用传给它的事件。确认额度耗尽后，等重置再发 `继续`。插件不会购买额度或预约重试。
- **[应用请求控制器](docs/INTEGRATION.zh-CN.md)** 可以拦住经过它的新请求。已放行或绕开它的请求仍可能继续。

</details>

<details>
<summary><b>等了 335 秒，AI 究竟有没有接着发请求？</b></summary>

[受控测试](docs/TESTING.zh-CN.md)用了真实的 Codex 运行环境和预先写好响应的本地服务。表单等待 335 秒，服务收到 **0 次新增请求**。另一次测试取消了表单，随后收到 **1 次请求**。异步调用被拒绝后，模型也可能继续请求。

[本地核查工具](GUIDE.zh-CN.md#核查本地对话)能统计记录里的事件和用量，无法核算账单，也无法恢复服务商内部的推理状态。

</details>

<details>
<summary><b>隐私、兼容性与源码</b></summary>

你提交的答案会交给当前智能体。本地钩子记录不含对话正文、答案或凭据。主动交给请求控制器保存的检查点会以明文留在本机。

可选工具需要 Python 3.9 以上版本和 SQLite。已在 macOS 上测试 Codex 接入。其他系统和 [Claude Code](adapters/claude-code/README.zh-CN.md) 仍需在对应环境实测。

[技能指令](SKILL.zh-CN.md) · [暂停与继续](references/workflow.zh-CN.md) · [源码](scripts/) · [测试](tests/) · [MIT 许可证](../LICENSE)

</details>
