# TimeStop

**Stop avoidable model requests while your AI waits for your answer.**

<!-- downloads -->

[Download English ZIP](https://github.com/coconut45666-sudo/MY-AI-Skills/raw/refs/heads/main/timestop/downloads/timestop-en.zip) · [简体中文](README.zh-CN.md) · [Setup guide](GUIDE.md) · [SHA-256](downloads/SHA256SUMS.txt) · v2.0.0

![Animated local replay: TimeStop asks twice at once, avoids routed model requests while an answer is missing, then accepts the complete batch](docs/images/timestop-actions.gif)

A replay of the [text fallback](scripts/questions.py) and the optional [application gate](scripts/gate.py), **not** a recording of a running host. The hold can prevent *new* requests on supported paths; it cannot stop already-running inference, prove zero token use or guarantee a zero bill. The gate only controls requests routed through it; a text skill alone cannot enforce this hold. [See the exact fallback output](docs/images/fallback-output.svg) and [isolated Codex results](docs/TESTING.md).

<!-- /downloads -->

## Try it in an idle chat

Install **one language**. Import the `timestop` folder as a [text skill](GUIDE.md#portable-skill-only), or use the [local Codex plugin](adapters/codex/README.md) for forms and pause commands.

> Use TimeStop. Before designing my album, ask me for a layout (Full photo or Grid) and a title. Wait for both. Don’t create any files.

In text mode, look for `[[TIMESTOP WAIT 2]]` and two numbered questions at the end of the turn. Send both answers in one message.

```text
1. Full photo
2. Afterglow
```

With a compatible synchronous form, try leaving the title blank. The tool should wait for the missing answer.

**Need to interrupt work already in progress?** Press your host’s **Stop** button. Check what finished before resuming in the same chat. A text skill alone cannot freeze a running request.

<details>
<summary><b>What does each setup actually pause?</b></summary>

- **Skill only** asks the agent to end its turn. A partial reply or an autonomous host can start more work.
- **Synchronous MCP form** holds the tool result until the required fields are complete. Other calls, cancellation and timeouts are outside its control.
- **[Codex plugin](adapters/codex/README.md)** adds per-chat commands, input checks and counters for events the host delivers. After a confirmed quota error, wait for the reset and send `Resume`. It never buys credits or schedules a retry.
- **[Application gate](docs/INTEGRATION.md)** blocks new model calls routed through it. Calls already admitted or routed elsewhere can continue.

</details>

<details>
<summary><b>Did the agent really wait for 335 seconds?</b></summary>

In a [controlled test](docs/TESTING.md) with a real Codex runtime and a scripted local provider, the provider received **zero additional requests** during a 335-second form wait. Canceling a form in a separate test triggered **one** follow-up. A rejected asynchronous call also allowed another request.

The [local audit](GUIDE.md#check-a-local-session) counts recorded events and usage. It cannot measure your bill or recover a provider’s hidden state.

</details>

<details>
<summary><b>Privacy, compatibility and source</b></summary>

Submitted answers reach your agent. Local hook records omit conversation text, answers and credentials. Checkpoints you explicitly save through the application gate are stored locally in plain text.

Optional tools require Python 3.9+ with SQLite. Host integration was tested on macOS with Codex. Other systems and [Claude Code](adapters/claude-code/README.md) still need host-level verification.

[Skill](SKILL.md) · [Workflow](references/workflow.en.md) · [Source](scripts/) · [Tests](tests/) · [MIT license](../LICENSE)

</details>
