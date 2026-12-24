# Codex local plugin

[简体中文](README.zh-CN.md) · [Installation guide](../../GUIDE.md)

Use this in a local Codex conversation that supports plugins and hooks. This adapter does not control the ChatGPT cloud, remote tasks, other desktop applications, subagents or jobs already started. It never edits a conversation, logs into a service or approves its own hooks.

## Preview and apply

From the `timestop` folder, launch `adapters/codex/TimeStop.command` on macOS, use the experimental `TimeStop.cmd` on Windows or run the commands below. The first command previews the change. Only run the second after checking the version. Use the Python installation you plan to keep.

```sh
python3 -B scripts/install_codex.py --lang en
python3 -B scripts/install_codex.py --lang en --apply
```

The installer looks for the local CLI in the standard macOS app locations and then the executable search path. It builds a marketplace under TimeStop's local data directory with an absolute path to that Python interpreter. It invokes the Codex plugin CLI for `timestop-native@timestop-local`. It accepts the original macOS 1.1 installation and local TimeStop builds 2.0.0-rc.1 and 2.0.0. It refuses unfamiliar or disabled registrations. A failed switch attempts to restore the previous source. Recheck the plugin list after a failure. Old source files and 1.1 data stay separate. Reactivate protection in each conversation after upgrading.

End active work, reopen the host, inspect the eight commands in [the generator](../../scripts/package_plugin.py) and the [hook source](../../scripts/hooks.py). Review them in the host's own UI. A change to a hook or its path can require another review. If trust is unavailable, use the portable skill. No installer writes your trust decisions.

## Commands in an idle chat

Send each command separately, with no other text unless shown. A local block message for a command is expected. It means the command was handled before being forwarded. Check for the local event and version, not a model's own claim.

| Command | Effect |
| --- | --- |
| `TimeStop on` | Turn on for this chat. `TimeStop on forms` or `TimeStop on text` also sets a mode. |
| `TimeStop status` | Show holds, form count, observed model starts, starts during holds and attempted async redirects. |
| `TimeStop text` / `TimeStop forms` | End the turn with numbered questions, or prefer a blocking form. |
| **Stop** in the host / `TimeStop pause` | Use Stop for a running turn. The command locks subsequent ordinary prompts when received. |
| `Resume` / `Resume: updated scope` | Let the next prompt through. After a quota error, verify availability first. With an outstanding text group, include every numbered answer after `Resume: `. |
| `TimeStop recover form` | If the form disappeared and the old turn is confirmed stopped, flag the questions for re-asking. The manual hold remains. |
| `TimeStop en` / `TimeStop zh` | Switch local feedback. The bridge also considers the question language. |
| `TimeStop off` | Remove this chat's local marker, including outstanding holds. This does not cancel an active call. |

A direct TimeStop form call seen by `PreToolUse` can also activate the rule. A one-off invocation hidden inside a host wrapper can miss this step. Explicit activation in an idle turn is easier to check. Never assume a message steering a running turn is a local command.

## Limits to check

- The adapter listens for `SessionStart` on resume or compaction, `UserPromptSubmit`, `PreToolUse`, `PostToolUse`, `Interrupt`, `Stop`, `PreModelRequest` and `PostModelRequest`. It uses ordered, nonempty lines for numbered text replies. A single required field accepts one nonempty reply. The agent must check meaning.
- [Codex's hook reference](https://learn.chatgpt.com/docs/hooks) documents tool coverage and diagnostic model events. Some hosted tools can bypass local hooks. A denial can cause a model follow-up. Counters cover only delivered events and can be incomplete.
- A recognized exhausted-quota failure locks later prompts. Generic throttling alone is insufficient. The user decides when to resume. An early resume can hit the limit again. There is no account polling or automatic restart.
- Submitted answers enter normal conversation history. Hook state contains counters, flags, opaque identifiers and settings under the host's plugin data folder or the [local fallback](../../docs/INTEGRATION.md). No hook database stores answers or prompts. Optional state is separate from the application's dispatch gate.

## Roll back or remove

Use the menu, or choose one command below from this folder. The first restores the previous macOS 1.1 source when still present. The second removes the 2.0.0 registration. Neither deletes the user's history or old source folders. Reopen Codex and review the resulting registration.

```sh
python3 -B scripts/install_codex.py --action restore-1.1 --apply
python3 -B scripts/install_codex.py --action remove --apply
```

For build-only inspection, choose an empty destination outside the skill and run `python3 -B scripts/package_plugin.py --host codex --lang en --out ../timestop-preview`. This step does not register a plugin.
