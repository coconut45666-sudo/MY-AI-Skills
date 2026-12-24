# Claude Code adapter · experimental

[简体中文](README.zh-CN.md) · [Portable instructions](../../GUIDE.md)

For a text-only workflow, use a personal skill as described in the guide. To try the optional plugin instead, use Python 3.9+ and choose an empty destination outside the skill. Run from the `timestop` folder.

```sh
python3 -B scripts/package_plugin.py --host claude --lang en --out ../timestop-claude
claude --plugin-dir ../timestop-claude
```

Inspect the generated `.claude-plugin/plugin.json`, `.mcp.json` and `hooks/hooks.json`. Use the same computer and interpreter used for the build. Only review and approve the local commands you understand. The directory flag is session-scoped. To stop loading this build, restart without it. See [plugin development](https://code.claude.com/docs/en/plugins) and [hook events](https://code.claude.com/docs/en/hooks).

The adapter bundles a skill, a stdio MCP server and five hooks. The hooks cover prompt submission, before and after tool use, session resume or compaction, and turn completion. Use a normal local main conversation. Named agent modes and subagents are outside this adapter. `TimeStop on` and `TimeStop status` should be handled locally. If that is missing, assume the plugin did not intercept. Try the [two-question check](../../GUIDE.md#verify-the-behavior) before relying on forms. Use the host's native interrupt and verify the turn ended.

Manifest generation, direct hook events and the bridge protocol have local test coverage. A live Claude Code client, its form renderer, interruptions and quota semantics are unverified. This adapter has no automated quota detection or model-request counter. Status explicitly marks those events unavailable. Use the portable final-message fallback if the host cannot wait synchronously.
