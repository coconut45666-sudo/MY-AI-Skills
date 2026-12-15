# Anchor

Create a small website or share an existing one through WorkBuddy.

**做个能发给朋友的网站。** 适合个人作品、课程作业和小工具演示。需要 WorkBuddy 的轻量发布或发布应用能力。沙盒重建可能让网站回到上次成功发布的快照，请另存重要文件。

[Download the WorkBuddy ZIP](https://github.com/coconut45666-sudo/MY-AI-Skills/raw/refs/heads/main/packages/anchor-workbuddy.zip) · [Guide](GUIDE.md) · [Agent instructions](SKILL.md)

### What would you like to do?

| Goal | Try saying |
| --- | --- |
| Start with an idea | “Use Anchor to make a mobile-friendly event page. Let me preview it first.” |
| Share a local site | “Publish this website through WorkBuddy and check the link as a visitor.” |
| Show selected files | “Add these two PDFs to my page. Check that visitors can read them and can't change them.” |
| Update a site | “Check what could disappear on update. Verify a backup before changing anything live.” |

The standard skill directory is `anchor/`. The downloadable WorkBuddy package adds host-specific display metadata. Hosting, quotas and access depend on your WorkBuddy account. Installing the instructions in another agent does not add a publishing service.

### If a link looks wrong

- **The address starts with `localhost`, `127.0.0.1` or `file:`.** This is a local preview. Ask to publish through the available WorkBuddy channel.
- **Photos load only for you.** Check relative asset paths, browser-only storage and access permissions. Try the published link in a private window.
- **A login or direct page refresh fails.** See the [packaging and proxy guide](references/publish-adaptations.md).
- **Content disappeared after an update.** Preserve what is still accessible and review the [recovery checklist](references/data-durability.md) before publishing again.
