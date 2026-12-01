# Anchor — Complete Guide

*Publish it once. Anchor it for good.*

A skill that turns a locally runnable Node.js + SQLite full-stack app into a public, clickable URL — without signing up for Cloudflare, buying a server, or touching DNS — and keeps uploaded data safe across sandbox rebuilds.

The goal is simple: **let more people get the website they want, quickly and for free.** The fact that it also works in mainland China without a VPN is a bonus, not the point.

Version 1.0.0 · MIT · Last verified against a live deployment on 2026-11-30.

---

## 1. What this skill does

It packages a hard-won set of rules for publishing **self-contained Node apps** through WorkBuddy's "Publish App" (sites) capability:

1. adapt the project so the publish sandbox does not strip the files it needs;
2. fix the reverse-proxy same-origin (CSRF) failure that otherwise breaks every real browser login;
3. publish with the exact flags that avoid sandbox-side rebuild timeouts;
4. verify from the public internet, including browser-style headers;
5. keep data rebuild-safe via a `seed-data/` snapshot, with read-only backups and optional scheduled consolidation.

It is the answer to one specific question: *"I have a working app on my laptop. How do I give people a link they can just click — without signing up for Cloudflare, without buying a server, and without losing my files when the runtime resets?"*

---

## 2. Why this skill exists (research result)

A 2026-11-30 survey of GitHub and the WorkBuddy skill marketplace found no existing skill covering this combination:

| Existing option | Why it does not fit |
| --- | --- |
| `html-deploy`, `edgeone`, `pagepub` | Single static HTML only; cannot run a Node server or SQLite |
| `publish` (yc-software/qm) | Explicitly states "No public URL"; scope-bound; needs a different `apps` tool |
| `neynar-deploy`, `vercel-deploy`, `netlify-deploy` | Stateless Vite/Next/Hono targets; no local SQLite or file storage |
| `PinMe` (3.7k stars) | Built on **Cloudflare Workers + D1** — exactly what must be bypassed — and requires rewriting the app to its architecture |
| `node-deploy`, generic `deploy` skills | Cover build/start commands only; do not address filtered build output, gateway host rewriting, or data rebuilds |

Conclusion: no off-the-shelf skill covered **zero-signup publishing + no server + data survives rebuild**, so this skill was created.

---

## 3. Advantages

- **No Cloudflare account, no credit card, no DNS setup.** The app runs as a single-port Node HTTP service behind `CloudStudio Gateway`. Verify with `curl -s -I https://<domain>/ | grep -i '^server:'` — expect `Server: CloudStudio Gateway`.
- **No server to buy or maintain.** From a working local app to a shareable HTTPS link in minutes — the lowest-friction path for someone who just wants their idea online.
- **Works broadly, including mainland China.** The link is reachable from any device, anywhere; in regions where Cloudflare is blocked or slow, this is a practical alternative. No VPN needed there.
- **One share link, stable across updates.** Republishing keeps the same URL.
- **Works with existing code.** No rewrite to Workers/D1/Vercel functions. The original React + Node + SQLite project stays intact.
- **Self-contained runtime.** The server bundle imports only Node built-ins, so the sandbox needs no `npm install` at startup — avoiding 60-second build timeouts.
- **Three hard-won fixes included**: filtered `dist/` → `public-web/` fallback; filtered `data-runtime/` → `seed-data/` restore; gateway `Host` rewriting → trusted-origin whitelist.
- **Data consolidation is file-aware**: handles additions, deletions, and archive/restore state, with three safety valves against accidental mass deletion.
- **Fully automated option**: a daily automation can back up, consolidate, and republish only when something actually changed.
- **Honest about its limits**: the skill explicitly tells users which data is protected and which is not.

---

## 4. Disadvantages and constraints

- **Requires WorkBuddy's sites capability.** This is not a generic deploy tool; it depends on a specific publishing channel.
- **One HTTP port only.** No MySQL, PostgreSQL, Redis, or external queues. SQLite + local files are required.
- **Node >= 22.5** is needed for the built-in `node:sqlite` module.
- **Custom adaptations are mandatory.** Skipping `public-web/`, `seed-data/`, `env.config`, or `PUBLIC_ORIGIN` will break the live site in non-obvious ways.
- **Data protection is partial.** File-type data can be consolidated; password changes, daily reports, and settings revert on republish.
- **Consolidation is not instantaneous.** Files uploaded between the last consolidation and a rebuild can still be lost. A daily schedule leaves up to 24 hours of exposure.
- **Republishing restarts the service briefly** (a few seconds) and resets runtime state to the snapshot.
- **The link is public.** Anyone with the URL can reach the login page; default passwords must be changed.
- **Not a permanent hosting contract.** Platform maintenance or resource recycling can still affect the runtime; full permanence needs your own server or a managed database.
- **Python 3 needed for the bundled scripts** (standard library only, no pip installs).

---

## 5. Who this skill is for

**Good fit:**
- Anyone with a locally working Node + SQLite app who wants a shareable link quickly — students, indie makers, hobbyists, small teams.
- People who want to avoid the usual account/credit-card/DNS setup just to put an idea online.
- Teams that need an internal-style tool reachable by colleagues or clients on any device.
- People who previously used Cloudflare Workers and want a simpler path (or hit access problems in mainland China).
- Prototypes, demos, reporting dashboards, document hubs, and small collaboration tools.
- Users who accept "good enough persistence" via snapshots and can run backups after important uploads.

**Bad fit:**
- Production systems requiring guaranteed durability, audit trails, or compliance.
- Apps with relational data that must never revert (financial records, orders, HR data).
- Projects depending on external databases, caches, or message queues.
- Static one-page sites (use `html-deploy` instead).
- Mini programs or Java/Maven projects (use the vendor toolchain).
- Organizations that already own servers/domains — a conventional deployment is simpler and more durable.

---

## 6. How to use the skill

### 6.1 Install

Copy the `selfhosted-node-site-publish/` folder into your skills directory (e.g. `~/.workbuddy/skills/`), or install the packaged zip from a skill marketplace. The folder must contain `SKILL.md` at its root.

### 6.2 Trigger it

Ask naturally, for example:
- "Publish this Node project as a link everyone can open."
- "Deploy my app without Cloudflare."
- "Make a public URL for this site and keep the uploaded files after rebuild."

The agent should load the skill automatically from its description. If not, name the skill explicitly.

### 6.3 Run the workflow

The agent will:

1. **Check consent** — publish only if your latest message asks for it.
2. **Adapt the project** — add `public-web/`, `seed-data/`, `env.config`; set `PUBLIC_ORIGIN`; make SQLite journal mode configurable.
3. **Rebuild the server bundle** (`node scripts/build-server.mjs`). This step is easy to forget: editing `server/*.ts` without rebuilding means the deployed bundle still contains the old code.
4. **Publish** with `installCmd: ""` and `startCmd: "node dist-server/server.mjs"`.
5. **Verify** with `scripts/check-publish.py` or equivalent: homepage, health, login with browser-style `Origin`, cross-site rejection, cookie parsing.
6. **Set up data safety** — run `backup-online.py`, then `sync-online-to-seed.py`, and republish only when `needsPublish` is true.
7. **Optionally schedule** the daily automation.

### 6.4 Configure the scripts

Copy `scripts/publish.config.example` to `scripts/publish.config` and fill in:

```ini
HOST=your-app.app.workbuddy.host
SHARE=?sharecode=YOUR_CODE
USER=admin
PASSWORD=your_password
WORKSPACE=C:\path\to\your\workspace
PROJECT_DIR=your-project-folder
```

All values can also be set via environment variables (`BACKUP_HOST`, `BACKUP_SHARE`, `BACKUP_USER`, `BACKUP_PASSWORD`, `BACKUP_WORKSPACE`, `SEED_DIR`).

### 6.5 Manual commands

```bash
# read-only full backup
python scripts/backup-online.py

# preview what consolidation would do
python scripts/sync-online-to-seed.py --dry-run

# consolidate; then check backups/.last-sync.json
python scripts/sync-online-to-seed.py

# public verification
python scripts/check-publish.py
```

---

## 7. Output compatibility

| Artifact | Compatibility |
| --- | --- |
| **Published link** | HTTPS URL on `*.app.workbuddy.host`; works in mainstream browsers on desktop and mobile; served by CloudStudio Gateway, not Cloudflare |
| **Frontend** | React/Vite SPA served from `public-web/`, with SPA fallback to `index.html` for in-app routes |
| **Backend** | Single-port Node ESM bundle; only `node:` imports; no `node_modules` needed at runtime |
| **Database** | SQLite via Node's built-in `node:sqlite`; journal mode configurable (`WAL` locally, `DELETE` recommended in restricted sandboxes) |
| **File storage** | Local filesystem under `objects/`, copied from `seed-data/objects/` on first boot; Range/ETag supported |
| **Config** | `env.config` (shipped) + `.env` (local fallback); secrets stay server-side |
| **Backups** | `backups/live-backup-<timestamp>/` with JSON data exports and downloaded file bodies |
| **Consolidation state** | `backups/.last-sync.json` with a `needsPublish` flag |
| **Automation** | WorkBuddy recurring automation; daily by default, customizable |

**Not compatible with:** external databases, serverless functions, static-only hosts, mini programs, Java/Maven, applications requiring persistent WebSocket sessions across rebuilds.

---

## 8. Reset risks — detailed

### 8.1 The two-state model

| State | Lives in | Changed by | Rebuild behavior |
| --- | --- | --- | --- |
| Publish package (includes `seed-data/`) | platform-side snapshot | republish only | persists |
| Runtime disk (`data-runtime/`) | inside the sandbox | running app | replaced from publish package |

A backup written by the app into its own runtime disk lives next to the original data, so both disappear together. There is no write path from the sandbox back into the publish package. The only way to make a file an "initial file" is to merge it into `seed-data/` **locally** and republish.

### 8.2 When does a reset happen?

| Trigger | Reset? | Explanation |
| --- | --- | --- |
| **Republish / "update live"** | **Yes** | The runtime disk is restored from the new publish package. This is the most frequent trigger. |
| **Delete the application** | **Yes, permanent** | Data is unrecoverable. Export before deleting. |
| **Platform maintenance / resource recycling / instance migration** | **Possible, timing unknown** | No public schedule; cannot be predicted or controlled. |
| **Idle instance recycling** | **Possible** | Some runtimes suspend and wake instances; persistence varies. |
| **Normal visits, multi-user login, uploads, downloads** | **No** | These are ordinary reads/writes. |
| **Closing the browser, shutting down your PC, switching devices** | **No** | State is server-side and unaffected. |

### 8.3 What is protected vs. at risk

| Data | Protected after consolidation? | Notes |
| --- | --- | --- |
| Uploaded files (documents, images, PDFs, CAD, etc.) | **Yes** | Bodies and database rows are mirrored into `seed-data/`. |
| Deleted files | **Yes** | Removal is mirrored, so files do not "resurrect" after republish. |
| Archive / restore state | **Yes** | `archived` flag is synced. |
| Files uploaded after the last consolidation but before a rebuild | **No** | Exposure window equals the consolidation interval (24h with a daily schedule). |
| Changed login passwords | **No** | The account API deliberately does not return password hashes; republish reverts to the snapshot password. |
| Daily reports and structured settings | **No** | Not exported into the seed database; republish reverts them. |
| Any state written outside `data-runtime/` / `seed-data/` | **No** | Not captured by the consolidation script. |

### 8.4 Safety valves in the sync script

Before deleting anything from the snapshot, all of these must hold:
1. every scope/archived list request returned HTTP 200;
2. the online file list is non-empty;
3. pending deletions are at most `max(3, snapshot_count / 2)`.

If any valve fails, deletion is skipped and reported. A partial API response must never wipe the snapshot. Every sync also copies the previous `seed-data/` to `backups/seed-before-change-<timestamp>/` so a bad change can be rolled back.

### 8.5 Recommended practices

- Run a read-only backup after every batch of important uploads.
- Republish only when `needsPublish` is true — avoid unnecessary restarts.
- Keep at least the last three backup snapshots and pre-change seed copies.
- If you change passwords or fill reports online frequently, either extend the sync to those tables or move to a managed cloud database / your own server.
- Warn every end user that the link is public and default passwords must be changed.

---

## 9. Risks during use (operational)

- **Forgetting to rebuild the bundle** after editing `server/*.ts` → deployed code stays old. Always run `node scripts/build-server.mjs` before publishing.
- **Publishing without browser-style verification** → login looks fine to scripts but returns 403 in real browsers. Always send `Origin` and `Referer` in verification.
- **Misparsing gateway cookies** → false 401s. Parse all `Set-Cookie` segments, including `__wb_rsc`.
- **Deleting from a partial API response** → snapshot wiped. The three safety valves exist for this; do not bypass them.
- **Secrets in the publish package** → `env.config` is shipped; keep it out of public repos and rotate keys if exposed.
- **Public link abuse** → change default passwords and consider access controls.
- **Assuming the daily automation is instant** → same-day files are still exposed until the next run.

---

## 10. Bundled files

| File | Purpose |
| --- | --- |
| `SKILL.md` | Main workflow and decision rules |
| `GUIDE.md` | This document |
| `references/publish-adaptations.md` | Exact code patterns for publish adaptations |
| `references/data-durability.md` | Durability model and reset risk matrix |
| `references/automation.md` | Scheduled consolidation recipe |
| `scripts/backup-online.py` | Read-only full snapshot |
| `scripts/sync-online-to-seed.py` | File-state consolidation with safety valves |
| `scripts/check-publish.py` | Public verification incl. browser Origin and cookie parsing |
| `scripts/publish.config.example` | Configuration template |
| `_meta.json` | Publishing metadata |

---

## 11. Verification status

The bundled `check-publish.py` was run against a real live deployment on 2026-11-30:

```
[OK] homepage returns 200 with full HTML
[OK] backend health 200
[OK] login with browser-style Origin 200
[OK] gateway + session cookies both issued
[OK] session persists across requests
[OK] cross-site origin rejected (403)
Result: 6/6 passed
```

Scripts were syntax-checked with Python 3.13; `SKILL.md` frontmatter is valid; no project-specific hardcoding remains in the scripts.
