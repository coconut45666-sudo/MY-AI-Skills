---
name: anchor
description: "Create or prepare a small website and share it through WorkBuddy. Use for requests like 'make a website I can send to friends', 'publish without a Cloudflare account', '把本地网站发给朋友', '做个作品集并上线' or '更新网站前保留上传文件'. Covers static sites, single-port Node.js apps, visitor checks and sandbox reset risks. Publishing requires a compatible WorkBuddy capability."
license: MIT
metadata:
  author: coconut45666-sudo
  version: "2.0.0"
allowed-tools: Read Glob Grep
---

# Anchor

Help the user get a website that opens on someone else's device. Speak their language and handle technical steps for them. Keep credentials, private URLs and backup contents out of logs and prompts.

## Start with the simplest site that fits

- **Starting with an idea** — build a working local preview from the brief. For a portfolio, event page, album or guide, use a static site with relative asset paths. Use content the user can share. Avoid adding a backend, database or login without a reason.
- **Existing website** — inspect how it builds, serves assets and saves uploads. Keep its stack and access rules when supported. A local file path, browser storage or `localhost` URL alone cannot share a file with another visitor.
- **Shared uploads or login** — use the existing application or a single-port Node service with appropriate access controls. Separate who can view content from who can upload, replace or delete it. Never grant public write access just to make a file visible.

Check whether this WorkBuddy session supports the required publishing route. Use lightweight publishing for static content when available, or Publish App (sites) for a self-contained Node service. If hosting is unavailable or the runtime is incompatible, finish the requested local work and explain what remains. Do not invent a public URL, switch providers or enable a paid service without permission.

## Before publishing

1. Distinguish a preview from an authorized first publish or update. Verify the target and audience. A request to build, inspect, back up or install this skill alone is not permission to publish.
2. Explain what will be visible and what a reset can erase. A fresh sandbox can start from the last successfully published snapshot. Later uploads, edits and deletions on its disk can be lost even if the link still opens.
3. For an existing site with runtime data, follow [the recovery checklist](references/data-durability.md) **before replacing the live version**. Use the app's own export. Check against an independent source inventory, preserve the earlier snapshot and test restoration. If the live inventory is unavailable, say completeness is unverified. Stop on incomplete backup, failed sync, unsupported state or unresolved data loss. For an explicitly requested repeatable workflow, see [the run checks](references/automation.md).
4. Follow [the packaging guide](references/publish-adaptations.md). Build locally and stage only reviewed files in a fresh directory outside the project. Optional helpers from this skill are `python scripts/stage-site.py static PUBLIC_DIR NEW_DIR` and `python scripts/stage-site.py node PROJECT NEW_DIR`. Both forms omit runtime data. Use the documented snapshot option for stateful updates.
5. Keep `.env`, `publish.config`, credentials, private exports and backups out of Git and the uploaded directory. Only non-sensitive settings belong in `env.config`. Use private runtime injection for secrets. Stop if a required credential cannot be supplied safely.
6. For a selection such as “only these three photos”, copy the chosen items into a clean public folder. Use `--public-list` with the approved paths including page assets. Check the final inventory for unrelated files, even if the page never links to them. Test the staged site locally and review what visitors can read and change.

## Publish and verify

Use the available WorkBuddy tool and its current schema only with explicit authorization for the reviewed target. Publish the staged directory. For updates, select the existing app. Stop on a failed or ambiguous result and investigate before retrying.

Use the returned link in a fresh visitor session. Check the real page, an image or intended download, a direct route refresh and mobile layout. If applicable, verify login, private file restrictions and restored content. Use only authorized test accounts and sample data. Never make private files public to pass a test.

Report the actual link, what a visitor can see, what you verified and what the user should save before an update. Clearly flag any unverified checks. Do not promise free hosting, universal reachability, a permanent URL or permanent storage.
