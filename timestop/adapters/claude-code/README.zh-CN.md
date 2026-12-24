# Claude Code 适配器 · 实验性

[English](README.md) · [通用安装说明](../../GUIDE.zh-CN.md)

只需要文字流程时，按指南安装个人技能。如果选择试用插件，请用 Python 3.9 以上版本，指定技能文件夹外的空目录。在 `timestop` 内运行以下命令。

```sh
python3 -B scripts/package_plugin.py --host claude --lang zh-CN --out ../timestop-claude
claude --plugin-dir ../timestop-claude
```

核对生成的 `.claude-plugin/plugin.json`、`.mcp.json` 和 `hooks/hooks.json`。在构建时使用的同一台电脑保留所选解释器。只审核并批准自己理解的本地命令。该目录参数只用于本次启动。下次不加这个参数即可停止加载。参考[官方插件开发](https://code.claude.com/docs/en/plugins)和[钩子事件](https://code.claude.com/docs/en/hooks)。

插件包含技能、标准输入输出 MCP 服务和五个钩子，分别覆盖提交消息、工具调用前后、会话恢复或压缩，以及本轮结束。请用普通的本地主对话。命名 Agent 模式和子代理不在此适配器覆盖范围。`开启时停` 和 `时停状态` 应由本地处理，否则按未拦截处理。依赖弹窗前请完成[两题验证](../../GUIDE.zh-CN.md)。需要中断时请用宿主自带的停止操作并核实当前轮次已结束。

本地已测试配置生成、直接输入的钩子事件和表单协议。还未在真实 Claude Code 客户端核实渲染、中断和额度行为。此适配器未接入额度自动识别和模型请求计数。状态中会明确显示这两项不可用。如果宿主不能同步等待，请使用以最终回复列题的方式。
