# Use Anchor with your agent

All agents use the same [anchor.zip](https://github.com/coconut45666-sudo/MY-AI-Skills/raw/refs/heads/main/anchor/downloads/anchor.zip). The skill teaches your agent how to prepare and share a site. Publishing also requires a compatible host or a sharing feature available to that agent.

## Install the standard skill

**ZIP import** — if your agent accepts standard [Agent Skills](https://agentskills.io/specification) archives, select the downloaded ZIP in its skill importer.

**Folder install** — unpack the ZIP once. Copy the entire lowercase `anchor/` folder into your project's skills directory. Keep `SKILL.md` directly inside `anchor/`. Avoid an extra `anchor/anchor/` layer.

| Agent | Project location of the installed file |
| --- | --- |
| [Codex](https://learn.chatgpt.com/docs/build-skills) | `.agents/skills/anchor/SKILL.md` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/anchor/SKILL.md` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `.agents/skills/anchor/SKILL.md` or `.gemini/skills/anchor/SKILL.md` |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/customizations/agent-skills) | `.agents/skills/anchor/SKILL.md` or `.github/skills/anchor/SKILL.md` |
| [OpenCode](https://opencode.ai/docs/skills/) | `.agents/skills/anchor/SKILL.md` or `.opencode/skills/anchor/SKILL.md` |
| [Cursor-compatible projects](https://cursor.com/docs/context/skills) | `.cursor/skills/anchor/SKILL.md` |

These are documented discovery paths. Tool access differs across clients, account plans and remote sessions. A cloud agent needs access to the files in its own workspace. If several agents read the same directory, one copy is enough.

For other clients, use their documented skill directory or ZIP importer. If a marketplace requires additional fields, use the folder or prompt method where available. Reload skills or open a fresh session. Ask *“Use Anchor to check how you could share a site here. Don't publish anything.”* The response should identify an available publishing route or explain that only local preparation is possible.

## No skill installer?

Paste the following request into any agent that can create a site or work with files. You can also attach [SKILL.md](SKILL.md) and the relevant reference files. Pasting a prompt does not install tools or grant account access.

> Make a small, mobile-friendly website using only the material I select. Check whether this session has a built-in publisher, an existing host, a temporary share link or just local tools. Show me a private preview first. Tell me who could open the link, how long it would work and what a reset might erase. Keep credentials and unrelated files out. Before updating a live site, verify an independent backup and test restoration. Do not publish yet.

When ready, describe the intended audience and give a separate publishing instruction.

> Publish the reviewed version using the existing host. My friends should be able to open it without signing in. Do not create a new account, start a paid service or expose a development server. Verify a real photo or download as a visitor. If public hosting is unavailable, give me the prepared site files and tell me what is missing.

## Check the result

1. Open the returned URL from a private window or a different device. A link that needs your own developer session will fail this test.
2. Open a photo or download a shared file. Check that private content still requires permission.
3. Check whether the link depends on a running preview, expires or requires an account. Save your original files independently.

The ZIP you install contains **agent instructions**. A website ZIP produced during a project contains **the website**, with `index.html` at its root. Upload only the latter to a compatible static host.

[Choose a publishing route](references/publishing.md) · [Build and stage a site](references/publish-adaptations.md) · [Protect updates](references/data-durability.md)
