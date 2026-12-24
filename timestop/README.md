# TimeStop

English · [简体中文](README.zh-CN.md) · v2.0.0

**Answer a group of questions before your agent continues.** TimeStop keeps choices and text fields together. You can also stop work, check what finished and resume in the same conversation.

<!-- downloads -->

| Language | Overview | Instructions | Package |
| --- | --- | --- | --- |
| English | [README](README.md) | [User guide](GUIDE.md) | [Download ZIP](https://github.com/coconut45666-sudo/MY-AI-Skills/raw/refs/heads/main/timestop/downloads/timestop-en.zip) |
| 简体中文 | [中文介绍](README.zh-CN.md) | [使用说明](GUIDE.zh-CN.md) | [下载中文安装包](https://github.com/coconut45666-sudo/MY-AI-Skills/raw/refs/heads/main/timestop/downloads/timestop-zh-CN.zip) |

[SHA-256 checksums](downloads/SHA256SUMS.txt) · [Tests and limitations](docs/TESTING.md)

## Inside this folder

- **Install** · [Codex](adapters/codex/README.md) · [Claude Code](adapters/claude-code/README.md) · [Language packages](downloads/)
- **Use the skill** · [Skill instructions](SKILL.md) · [Pause and resume](references/workflow.en.md)
- **Build and verify** · [Integration guide](docs/INTEGRATION.md) · [Source](scripts/) · [Tests](tests/) · [Package builder](maintenance/build_package.py)

If you cloned the repository, run `python3 -B scripts/setup_codex.py --lang en` from this folder to start the Codex installer. The ZIP includes a launcher for macOS.

<!-- /downloads -->

Install one language. For forms and pause commands in an existing Codex chat, follow the [local plugin setup](GUIDE.md). A skill-only installation uses a numbered message to end the turn.

## Try it

Install the `timestop` folder with your agent's skill manager, or give it [SKILL.md](SKILL.md). Ask in an existing conversation.

> Use TimeStop. Before drafting a report, ask me to choose PDF or HTML and supply a title. Wait until I answer both. Do not create any files.

A compatible form shows a format selector and a title field. With only the skill, expect one final message containing both questions. Reply on two lines, for example `1. PDF` and `2. Field notes`. Later questions should use the same format.

## Pick the level your host supports

| Setup | What happens while you decide | What it cannot promise |
| --- | --- | --- |
| Skill only | Instructs the agent to finish its turn with numbered questions. Works as a plain-text workflow without installing a program. | A hard lock. A partial answer, a background task or an autonomous host can start more work. |
| Synchronous MCP tool | Holds the tool result until all required fields are valid. Supports multiple choice and open text together. | Control over unrelated calls, hosts that return early, cancellation or timeouts. |
| Local Codex plugin | Adds per-chat commands, native interruption markers, input filtering and visible counters for events the host delivers. | Access to every desktop popup, cloud coordinator or ongoing generation. |
| [Application integration](docs/INTEGRATION.md) | Prevents new model attempts through the local dispatch gate while any hold remains. | Stopping a request already admitted or any route outside the gate. |

To interrupt now, use the host's **Stop** button. Resume in the same conversation after checking what actually finished. On a confirmed quota error, the Codex adapter holds further ordinary prompts. After the reset, send `Resume`. It never buys credits, switches accounts or schedules a message.

## What the tests showed

During a controlled 335-second wait, the local test provider received **zero additional requests**. A separate cancellation test produced one follow-up request. A rejected asynchronous tool call also let the model make another request. Test results apply to the specific paths measured. A running clock and a quiet screen are both poor evidence of token use.

The [audit command](GUIDE.md#check-a-local-session) can count recorded usage in a selected local Codex session. It does not measure your bill. No part of this project can save a provider's hidden inference state.

## Privacy and compatibility

The portable skill is text. The optional bridge, hooks and gate use Python 3.9+ with the standard library. The bridge has no HTTP client. Local hook records omit conversation text, answers and credentials. Submitted answers reach your current agent. An explicit checkpoint you save through the application gate is stored locally in plain text.

Tested on macOS with a real Codex runtime and a local scripted provider. Other systems and the [Claude Code adapter](adapters/claude-code/README.md) still need host-level verification. See [Codex setup](adapters/codex/README.md) and the [MIT license](../LICENSE).
