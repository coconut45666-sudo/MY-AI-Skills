# 让宿主接入时停

[English](INTEGRATION.md) · [安装指南](../GUIDE.zh-CN.md) · [测试](TESTING.zh-CN.md)

通用技能给 Agent 提供操作指引。要强制拦截，必须在宿主发出模型请求的路径上接入控制。请只报告接入组件实际能观察和控制的部分。不能据此推断整个桌面应用都已停止。

## 同步 MCP 表单

宿主支持 [MCP 表单交互](https://modelcontextprotocol.io/specification/2025-11-25/client/elicitation)时，用 Python 3.9 以上版本的绝对路径，通过标准输入输出启动 `-B -E -s /绝对路径/timestop/scripts/mcp_bridge.py`。加 `--zh` 默认使用中文。只注册一个名为 `timestop-native` 的服务。无需模型凭据、监听端口或网页。如果宿主使用 JSON 配置，请把示例路径换成本机绝对路径。

```json
{
  "mcpServers": {
    "timestop-native": {
      "command": "/绝对路径/python3",
      "args": ["-B", "-E", "-s", "/绝对路径/timestop/scripts/mcp_bridge.py", "--zh"]
    }
  }
}
```

单独调用 `timestop_ask_all`。不要把它放到可能提前返回或并行工作的包装工具中。

```json
{"language":"zh-CN","questions":[{"text":"格式？","options":["PDF","HTML"]},{"text":"标题？"}]}
```

- 一次 1 至 12 题。选择题给出 2 至 12 个不同选项。普通字符串兼容旧版，按开放题处理。选项会转换成枚举字段。具体样式由客户端决定。
- 程序发送 `q01`、`q02` 等必填字段。暂存在内存中的有效回答会保留，缺失的字段单独补问。取消后丢弃未交齐的答案。异常重复提交有次数限制。宿主也可能有自己的超时时间。
- 只有 `state=answered` 并且 `responses` 齐全才能继续。不可用、取消或不完整时，直接以 `final_message` 中的题目结束这一轮，不自动重试。禁止收集凭据、审批或秘密。关键词保护无法覆盖所有情形。宿主的正常日志可能包含已提交的内容。
- 单个工具等待无法约束其他并行路径。需要更强的暂停时，请让宿主调度器同时停止并行请求。

## 为 Python 宿主接入请求控制器

让应用能导入 `scripts` 里的模块。使用稳定、无敏感信息、区分账号、宿主和对话的标识。所有进程必须使用同一个本机状态目录。仅复制文件夹不会自动接管任何应用。

```python
from gate import Paused, TimeStop

gate = TimeStop("editor/account-a/thread-17")
gate.checkpoint("已读取原文。下一步确认导出格式。")
questions = [{"text": "格式？", "options": ["PDF", "HTML"]}, "标题？"]
ticket = gate.ask(questions)
# 返回用户界面。由宿主保存原问题和本批标识。
# 等用户在界面中答完，再执行下一行。
gate.answer(ticket, questions, ["PDF", "现场记录"])

def attempt(send_one_stream):
    try:
        with gate.request():
            # 关闭隐式重试，在这里消费完整个响应流。
            return list(send_one_stream())
    except Paused:
        return None  # 交回本地界面，别把异常传给模型。
```

在**每次**请求、重试、备用模型调用、后台任务、压缩请求和子代理生成进入传输前的最后一步使用 `request()`。先前的 `status()` 只能用于显示。存储出错或校验失败时不要发送。SQLite 事务使同一个会话一次只放行一个请求。暂停前已获准的请求仍可能发出或完成。请使用宿主或服务方提供的中断功能，并核实是否停止。取消请求也不能证明零费用。

| 事件 | 宿主操作 |
| --- | --- |
| 手动暂停 | `gate.pause()`，在支持时另外中断已开始的工作。只有明确调用 `gate.resume()` 才解除手动暂停。 |
| 等待答复 | `gate.ask(questions)` 返回本批标识。宿主保存标识和原问题。只有匹配且答全的 `gate.answer(...)` 才解除本组等待。 |
| 确认额度用尽 | 在退出请求上下文前记录 `qid = gate.quota_hit(earliest_reset)["quota_id"]`。时间采用 Unix 秒整数或 `None`。不要安排重试。 |
| 额度恢复 | 通过获授权的非模型方式重新核实可用后，调用 `gate.quota_available(qid, verified=True)`。过期的标识无法解除新限制。到点和手动继续都不会自行解锁额度。 |
| 进程崩溃 | 先核实旧任务确实停止，再调用 `gate.recover(confirmed_stopped=True)` 释放遗留的占用。仍保留手动暂停。检查外部影响后再继续。 |

使用默认目录时，`python3 -B scripts/control.py pause --session editor/account-a/thread-17 --lang zh-CN` 可以控制已接入的应用。把 `pause` 替换为 `status` 查看状态，或用 `resume` 解除手动暂停。此本地命令不会调用模型，也无法暂停未改造的 Codex 客户端。Codex 和 Claude 的事件插件与这里的请求控制器相互独立，不会自动转发模型流量。

## 存储

本地文件为 `timestop-v2.sqlite3`。macOS 默认目录是 `~/Library/Application Support/TimeStop/Portable`，Windows 使用 `%LOCALAPPDATA%\TimeStop`，其他系统使用 `$XDG_STATE_HOME/timestop` 或 `~/.local/state/timestop`。钩子优先使用宿主的插件数据目录，备用位置是默认目录下的 `hooks/<宿主>`。请使用本机私有目录。数据库没有加密。会话标识和问题组保存为摘要，这无法保护容易猜出的文字。由应用主动交给它的检查点以明文保存，最多 2,048 个字符。切勿包含秘密。请勿靠删除数据库来恢复任务，里面可能还有其他会话的暂停状态。
