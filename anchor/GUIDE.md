# Your first shareable website

You can start with an idea, a folder of HTML files, or a working Node.js app. Anchor helps WorkBuddy make a local preview, prepare a clean package and check the hosted link. Use the platform's address without setting up Cloudflare or buying a domain.

## 1. Install Anchor

[Download the skill ZIP](https://github.com/coconut45666-sudo/MY-AI-Skills/raw/refs/heads/main/packages/anchor-workbuddy.zip). In WorkBuddy choose **Skills → Add Skill → Upload Skill** (技能 → 添加技能 → 上传技能). Select the ZIP, check that Anchor is enabled, then start a new conversation. See [WorkBuddy's installation guide](https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market).

For a file-based skill loader, copy only `anchor/` into its skills directory so the entry is `anchor/SKILL.md`. Keep the lowercase name. Other agents may read the skill but still lack the WorkBuddy publisher.

## 2. Pick a starting point

**Just an idea?** Describe what someone should see when they open the link.

> 用 Anchor 做一个周末读书会的介绍页。放上时间、地点和我选的海报，手机上也要好读。先给我看预览，不要发布。

**Already have a site?** Select its project folder first.

> Use Anchor to check if this local website can be shared with my classmates. Show me what would be public and what could disappear after a reset. Keep it local for now.

For a portfolio, event page or public collection of files, static pages are often enough. A site where visitors sign in, upload or change shared information needs a backend or suitable platform storage. The included server recipe covers a single-port Node service. Use the project's existing data tools when available.

## 3. Check who sees what

| What you want | How to check it |
| --- | --- |
| Everyone with the link can see the selected photos | Open a photo without signing in. Local paths or browser-only storage won't work on a friend's phone. |
| People can download a document | Open the actual file in a fresh session. Check that the page doesn't expose other files. |
| Only you can upload or delete | Check visitor permissions on the server as well as the buttons on the page. |
| Visitors can submit data | Use a sample entry with permission, verify it from another session and decide where it will be stored. |

Check that names, contact details and images are appropriate for the chosen audience. Keep original files in a separate place.

## 4. Publish when ready

> 用 Anchor 把这个网站发布到 WorkBuddy。给我分享链接，帮我从访客角度检查首页和海报，告诉我下次更新前需要保存什么。

The account needs lightweight publishing for static content or Publish App (sites) for the Node workflow. WorkBuddy provides the hosted URL. Availability, quotas and any fees depend on your account. Check [WorkBuddy website publishing](https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/App-Publishing/Web-App) for current options.

Open the link on another device or in a private window. Refresh an inner page, check the layout on your phone and open a real file. Share only the intended link. Treat an access code as a credential.

## 5. Before an update

Say you published a gallery with three photos, then uploaded a fourth. If a fresh sandbox starts from that package, the first three return. The fourth can disappear. The same risk applies to edits, deletions, settings or passwords stored only on the runtime disk.

> 暂时别更新线上网站。先帮我确认新增内容保存在什么地方，把需要保留的数据导出到沙盒外，在副本里验证能恢复，再告诉我更新会影响什么。

For a static site, keep the source and assets. For an app with changing data, use its supported export and restore tools. Follow the [recovery checklist](references/data-durability.md). If you cannot restore important changes, postpone the update. Keep the previous backup even after the new site looks healthy.

## Optional technical details

You do not need to run a script to ask Anchor to make a page. The local helpers require Python 3.11+ and its standard library. They package files already available to you and never log in to a website.

[Build and stage a site](references/publish-adaptations.md) · [Verify an exported snapshot](references/data-durability.md) · [Repeatable update checks](references/automation.md)

**Upgrading from 1.x** — replace the old skill with `anchor/`. Retire scheduled jobs that used the old login and sync scripts. Move any credentials out of old configuration files and keep prior backups private. The new version reads no project login configuration.
