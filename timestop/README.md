# TimeStop

**Stop avoidable model requests while your AI waits for your answer.**

<!-- downloads -->

[Download English ZIP](https://github.com/coconut45666-sudo/MY-AI-Skills/raw/refs/heads/main/timestop/downloads/timestop-en.zip) · [简体中文](README.zh-CN.md) · [Setup guide](GUIDE.md) · [SHA-256](downloads/SHA256SUMS.txt) · v2.0.0

![Recorded local test client: two questions together, missing title still waiting, then the agent continues after completion](docs/images/timestop-sample.gif)

Recorded from a **local test client** driving the real Codex app-server and TimeStop MCP form, with a scripted loopback provider. The form waits with one provider request, asks again only for the missing title, then the agent continues and the count reaches two. This is **not native Codex UI, a live provider test or a billing measurement**. It cannot stop already-running inference or unrelated host actions. [See the exact fallback output](docs/images/fallback-output.svg) and [isolated Codex results](docs/TESTING.md).

<!-- /downloads -->

## Reproduce the local form sample

Requires a local Codex CLI with plugin support and Python 3.11+. From the repository root, build a disposable local plugin, then start the sample client:

```sh
python3 timestop/scripts/package_plugin.py --out timestop/build/sample-market
TS_MARKETPLACE="$PWD/timestop/build/sample-market" python3 timestop/tests/sample_form.py
```

Open `http://127.0.0.1:8767/`. First leave the form unanswered; then choose a layout and submit with the title blank. The form requests only the title again; after you fill it, the scripted local provider gets one more request. The test creates a temporary Codex profile, binds only to loopback, and uses no account credentials. Restart the command for a fresh form.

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
