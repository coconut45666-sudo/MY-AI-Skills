# Use TimeStop in a conversation

[简体中文](GUIDE.zh-CN.md) · [Overview](README.md)

Choose **one** setup for each host. Do not register both a standalone bridge and the bundled plugin, or two translated copies of the same skill.

## Codex on your computer

For choices, local command feedback and interruption markers in an existing chat, use the [Codex plugin guide](adapters/codex/README.md). It includes the skill. Installing a skill folder alone never registers a hook. Do not use a working conversation as the first test.

1. Unzip on your computer and open the `timestop` folder. The optional tools need Python 3.9 or newer with SQLite. The plugin also needs the local Codex CLI with plugin support.
2. On macOS, open `adapters/codex/TimeStop.command`. On Windows, the experimental launcher is `adapters\codex\TimeStop.cmd`. Alternatively run `python3 -B scripts/setup_codex.py --lang en` from the folder. On Windows use `py -3` in place of `python3`. No administrator account or API key is required by TimeStop.
3. Select install. Check the preview. Typing `YES` changes the local TimeStop registration. It does not grant trust. Restart Codex after ending active work. Open **Settings → Hooks** or **Review hooks** in the composer. Check the eight commands from `timestop-native@timestop-local` before trusting them. If the host blocks the launcher, inspect the files and use the Python entry point. Leave OS protections in place.
4. In an idle local chat send `TimeStop on` by itself, then `TimeStop status` separately. Look for local feedback with `2.0.0`. If the model answers in prose or no local status appears, assume the hook is unavailable. Use the text workflow.

## Portable skill only

Unzip **one language**. Keep the containing `timestop` folder. Its top-level `SKILL.md` is the chosen language. Import the folder into a host that supports [Agent Skills](https://agentskills.io/specification). Typical personal locations are [Codex](https://learn.chatgpt.com/docs/build-skills) `~/.agents/skills/timestop/SKILL.md` and [Claude Code](https://code.claude.com/docs/en/skills) `~/.claude/skills/timestop/SKILL.md`. If a folder is already there, compare or back it up first. Reopen or reload the host. With no skill loader, attach the instructions as text. The host decides whether it follows them.

Invoke `$timestop` in Codex or `/timestop` for a standalone Claude Code skill. Ask for all choices together. With no verified blocking tool the agent should finish its turn with a numbered list. Reply once with every answer. A host that starts another turn on a partial reply may consume tokens. For other options see [Claude Code](adapters/claude-code/README.md) and [developer integration](docs/INTEGRATION.md).

## Verify the behavior

Try this in a low-risk conversation with no running jobs.

> Use TimeStop. Ask me for a format with PDF and HTML as options, and for a title. Wait. After both replies, ask a second question with two options. Do not create files or take any other action.

- A compatible form holds the first tool call while required fields are incomplete. The next question should also appear in TimeStop. Clients choose how to draw the options.
- In text mode the first final response should begin with `[[TIMESTOP WAIT 2]]`. Send `1. HTML` and `2. Field notes` on separate lines in one message. The hook rejects incomplete groups without saving a draft. An ordinary untagged message has no such check.
- Use **Stop** to interrupt active work. Once the turn ends, check status and send `Resume` in the same thread when ready. On a known quota failure, wait for the provider to show availability before resuming. The plugin does not check your subscription.
- If a generic popup appears while work continues, press **Stop**, verify completion and use `TimeStop text`. A request counter can miss events. Verify important waits independently.

## Check a local session

Run one command from this folder with the actual local thread UUID or a selected JSONL path.

```sh
python3 -B scripts/audit.py --thread YOUR-LOCAL-THREAD-UUID
python3 -B scripts/audit.py --file "/path/to/one-rollout.jsonl" --json
```

`--since` selects question starts. `--until` cuts observation off at an ISO 8601 time including its offset. The thread shortcut reads the local Codex `state_5.sqlite` index read-only. Use a file if that format has changed. Only inspect files you control. The command prints counts and timestamps without conversation text or identifiers. Treat the results as private. Missing records or unsupported event layouts can leave the answer unknown. See [test method](docs/TESTING.md).

## Remove

For a folder-only installation remove that copy using the host's skill manager. For a local plugin, use its installer menu and the [rollback steps](adapters/codex/README.md). Unregistering leaves user data in place. Close the host before managing its files.
