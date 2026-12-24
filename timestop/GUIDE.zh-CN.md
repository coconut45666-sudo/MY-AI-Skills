# 在原对话里使用时停

[English](GUIDE.md) · [功能说明](README.zh-CN.md)

同一个宿主只选一种安装方式。安装插件时不用另外注册表单服务或安装第二份同名技能。两个语言包选一个即可。

## 在本机 Codex 使用

需要选择题、本地指令反馈和中断记录时，用[原对话插件](adapters/codex/README.zh-CN.md)。插件自带技能。只复制技能文件不会注册钩子。首次试用建议选择一条没有重要任务的对话。

1. 解压，打开 `timestop` 文件夹。可选工具需要带 SQLite 的 Python 3.9 或更高版本。原对话插件还需要支持插件管理的本地 Codex CLI。
2. macOS 可以打开 `adapters/codex/TimeStop.command`。Windows 的实验性入口是 `adapters\codex\TimeStop.cmd`。也可以在文件夹内运行 `python3 -B scripts/setup_codex.py --lang zh-CN`。Windows 可将 `python3` 换成 `py -3`。时停本身不用管理员权限或 API 密钥。
3. 如果出现语言菜单，选择中文。随后选择安装。核对预览后，只有输入 `YES` 才会变更本机时停插件。安装程序不会替你信任钩子。结束正在运行的工作后重开 Codex，在**设置 → Hooks（钩子）**或输入框旁的**审核钩子**里，核对来源为 `timestop-native@timestop-local` 的八项命令后再信任。若系统阻止打开启动文件，可以先核实源码，再用 Python 入口，保留系统安全设置。
4. 在一条空闲的本地对话里**单独**发 `开启时停`，再单独发 `时停状态`。应看到带 `2.0.0` 的本地钩子反馈。如果只有模型的文字回复，或没有看到本地状态，请按钩子未生效处理，改用文字流程。

## 只安装通用技能

选一种语言解压，保留整层 `timestop` 文件夹。入口 `SKILL.md` 使用所选语言。用支持 [Agent Skills](https://agentskills.io/specification) 的宿主导入文件夹。常见个人目录是 [Codex](https://learn.chatgpt.com/docs/build-skills) 的 `~/.agents/skills/timestop/SKILL.md` 和 [Claude Code](https://code.claude.com/docs/en/skills) 的 `~/.claude/skills/timestop/SKILL.md`。如已有同名目录，先比较或备份。重新打开宿主或刷新技能。没有技能加载器时，可把技能说明作为文字交给 Agent，是否遵守仍由宿主和模型决定。

在 Codex 里用 `$timestop`，在单独安装技能的 Claude Code 里用 `/timestop`，说明要集中提问并等你答全。没有可信的同步提问工具时，Agent 应在本轮最后一次回复中编号列题并结束。请在一条消息里答完。只答一部分可能启动新一轮并消耗 token。其他方式见 [Claude Code](adapters/claude-code/README.zh-CN.md) 与[应用接入](docs/INTEGRATION.zh-CN.md)。

## 验证是否生效

选择一条没有后台任务的测试对话，发送下面这段文字。

> 使用时停。先让我在 PDF 和 HTML 里选择格式，再问我标题。等两项都答完，再用两项选择题确认是否需要封面。不要创建文件或进行其他操作。

- 在支持的表单里，必填项未答全时工具会保持等待。第二次也应该走时停。选项显示为下拉框、按钮或其他样式由宿主决定。
- 文字模式第一条最终答复应以 `【时停待答 2】` 开头。将 `1. HTML` 和 `2. 现场记录` 分两行、一次发完。钩子会拦下不完整的整组答案，不保留草稿。没有标记的普通提问不受这项检查保护。
- 运行中请用**停止按钮**。确认当前轮次结束后检查状态，准备好再在原对话发 `继续`。遇到明确的额度错误后，先在服务方确认可用，再恢复。插件不查询你的订阅。
- 如果出现普通弹窗，且 Agent 还在工作，请点**停止**，核实任务状态后发送 `时停文字`。本机计数也可能缺少宿主未提供的事件。重要场景请另行核实用量。

## 核查本地对话

在本目录运行以下任一命令。请替换为你自己的本地对话 UUID 或单个 JSONL 文件路径。

```sh
python3 -B scripts/audit.py --thread 你的本地对话UUID --lang zh-CN
python3 -B scripts/audit.py --file "/路径/单个对话.jsonl" --lang zh-CN --json
```

`--since` 筛选提问起点。`--until` 截止到指定的观察时间。请使用带时区的 ISO 8601 时间。按对话查找时只读本地 Codex 的 `state_5.sqlite` 索引。若格式变化，请指定文件。只核查有权读取的记录。输出只含时间和统计，不写出原文或对话标识。结果请保存在本地。缺少用量记录或事件格式不匹配时，无法判定。详见[实测方法](docs/TESTING.zh-CN.md)。

## 移除

只安装技能时，用宿主的技能管理器移除对应副本。安装插件时，用安装器菜单并参照[回退步骤](adapters/codex/README.zh-CN.md)。取消注册会保留本地数据。管理文件前先退出宿主。
