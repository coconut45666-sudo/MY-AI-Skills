# TimeStop 时停

**AI 等你回答时，不要继续发模型请求、浪费 token。**

<!-- downloads -->

[下载中文 ZIP](https://github.com/coconut45666-sudo/MY-AI-Skills/raw/refs/heads/main/timestop/downloads/timestop-zh-CN.zip) · [English](README.md) · [安装指南](GUIDE.zh-CN.md) · [SHA-256 校验值](downloads/SHA256SUMS.txt) · v2.0.0

![隔离本地测试客户端实录：两题同问，漏答标题仍等待，补齐后继续](docs/images/timestop-sample.gif)

实录界面是连接**真实 Codex app-server 与时停 MCP 表单的本地测试客户端**，模型服务是预设响应的回环模拟服务。漏答标题时仍为一次请求，补齐后才继续并增加到两次。这**不是 Codex 原生界面、线上账号或账单测试**；不能停止已发出的推理或宿主的其他操作。[查看准确的文字输出](docs/images/fallback-output.zh-CN.svg)及[隔离测试结果](docs/TESTING.zh-CN.md)。

<!-- /downloads -->

## 复现本地表单示例

需要支持插件的本机 Codex CLI 和 Python 3.11+。在仓库根目录执行以下命令，使用一次性测试配置，不登录个人账号：

```sh
python3 timestop/scripts/package_plugin.py --out timestop/build/sample-market
TS_MARKETPLACE="$PWD/timestop/build/sample-market" python3 timestop/tests/sample_form.py
```

打开 `http://127.0.0.1:8767/`，只选版式而不填标题，表单会只追问缺少的标题；填完才向本地模拟服务再发送一次请求。客户端只监听本机回环地址；要重新演示，重启命令。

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
