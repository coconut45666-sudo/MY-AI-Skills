---
name: anchor
description: "Turn a locally running Node.js + SQLite app into a public, clickable website without signing up for Cloudflare, buying a server, or configuring a domain. Zero-friction publishing for people who just want their idea online fast — with a repeatable recipe for kept data across sandbox rebuilds. Use when the user says 'make a link everyone can open', 'publish my app without Cloudflare', 'go live without buying a server', 'let more people use my website quickly', 'don't lose uploaded files after republishing', or 'survive sandbox resets'. Includes publish adaptations, reverse-proxy same-origin fixes, data consolidation, and automated backups."
description_en: "Publish a self-contained Node + SQLite app as a publicly clickable site with rebuild-safe data"
version: "1.0.0"
license: MIT
allowed-tools: Bash, Read, Write, Edit, WebFetch, ToolSearch, DeferExecuteTool, automation_update
display_name: "Anchor"
display_name_en: "Anchor"
---

# Anchor

> Publish it once. Anchor it for good.

Turn a locally running Node.js + SQLite app into a public, clickable website — no Cloudflare signup, no server purchase, no domain configuration. Made for people who want to get their idea online fast, and keep it working when the runtime resets.

## When to use

Use when the user asks to:
- publish / go live / deploy a website or full-stack app to a link anyone can open;
- get online without signing up for Cloudflare or buying a server/domain;
- share a working app with others quickly, with zero infrastructure setup;
- avoid the usual deployment friction (build configs, Workers/D1 rewrites, DNS);
- keep uploaded files safe when the runtime disk is reset.

A frequent bonus: the publishing channel is reachable in mainland China without a VPN — useful when Cloudflare is blocked or slow there, but not the point of this skill.

Do NOT use when:
- the deliverable is a single static HTML file — use `html-deploy` instead;
- the project needs MySQL / PostgreSQL / Redis / external queues — the publish sandbox exposes only one HTTP port;
- the project is a mini program or a Java/Maven app — use the vendor toolchain;
- the user already has their own server and domain — do a normal deployment instead.

## Core mental model (read before acting)

There are **two separate pieces of state**. Confusing them causes every "why did my data disappear" bug:

| Piece | Where it lives | Who can write it | Reset behavior |
| --- | --- | --- | --- |
| **Publish package** | held by the platform | only "republish" changes it | survives sandbox rebuild |
| **Runtime disk** | inside the sandbox | the running app writes here | replaced entirely on rebuild |

A backup written by the app into its own runtime disk is lost together with the original data. To survive a rebuild, new data must be merged into the **publish package** (a `seed-data/` snapshot shipped with the source) and then republished. See `references/data-durability.md`.

## How this avoids Cloudflare (and other setup)

The usual path to a public app means a Cloudflare account, Workers + D1, or a VPS + domain. This workflow runs the app as a single-port Node HTTP service published through WorkBuddy's "Publish App" (sites) capability — no Cloudflare signup, no DNS, no server to maintain. The live domain is served by `CloudStudio Gateway`. It also happens to be reachable in mainland China without a VPN, which is why some users arrive here after hitting Cloudflare access problems. Verify with:

```bash
curl -s -I https://<your-domain>/ | grep -i '^server:'
# expect: Server: CloudStudio Gateway   (not cloudflare)
```

There are no runtime Cloudflare dependencies in the source; only watermark scanners or smoke tests may mention the word.

## Step 0 — consent

Republishing overwrites what people are currently seeing. Only publish when the user's **latest** message asks to publish / go live / update the live site. Otherwise finish local work and ask first. Consent does not carry over between turns.

## Step 1 — make the project publishable

The sandbox gives **one HTTP port**, no external services, and filters build output. Apply these adaptations:

1. **Self-contained server bundle**: use esbuild with `external: ["node:*"]` only (do NOT set `packages:"external"`, or npm deps such as `fflate` will be missing at runtime). The bundle must import only Node built-ins.
2. **Frontend fallback**: the publish tool may filter `dist/`. Ship a copy under `public-web/` and have the server prefer it:
   ```ts
   const distDir = existsSync(path.join(root, "public-web", "index.html"))
     ? path.join(root, "public-web") : path.join(root, "dist");
   ```
3. **Seed data**: `data-runtime/` (or equivalent) is filtered. Ship a `seed-data/` snapshot and restore it on first boot **only if the database does not yet exist** (never overwrite existing user data).
4. **Env fallback**: `.env` is filtered by `.gitignore`. Ship an equivalent `env.config` and have the server load it first, then `.env`.
5. **Port and host**: listen on `process.env.PORT` and bind `0.0.0.0`.
6. **Configurable journal mode**: SQLite WAL needs shared memory and can hang on restricted filesystems. Support `SQLITE_JOURNAL_MODE=DELETE` and set `PRAGMA mmap_size = 0`.

See `references/publish-adaptations.md` for the exact code patterns.

## Step 2 — fix reverse-proxy same-origin (CSRF)

The gateway rewrites `Host` to an internal sandbox domain but only forwards `x-forwarded-proto`. If the server derives its origin from `Host`, a real browser's `Origin` header will never match and every login fails with 403 ("untrusted request origin").

Fix both places:
- `buildUrl()`: prefer `x-forwarded-host` / `x-original-host`; then `PUBLIC_ORIGIN` (only when a forwarding header is present, so local runs don't get a bogus `Secure` cookie); then `Host`.
- `sameOrigin()`: build a **trusted origin whitelist** (self + `PUBLIC_ORIGIN` + forwarded host), accept the browser `Origin` if it is in the whitelist, and still reject cross-site origins. Do not simply trust a custom header — that weakens CSRF protection.

Verification is mandatory: **always test login with a real browser-style `Origin` + `Referer`**. A probe with only `X-Dayun-Client: platform` has no `Origin` and will pass even while real logins are broken. `GET /robots.txt` echoes the server's self-computed origin via its Sitemap line — use it to diagnose.

## Step 3 — publish

Skip install and build in the sandbox; the bundle is self-contained and rebuilding Vite there causes 60-second startup timeouts.

```json
{
  "action": "deploy",
  "directory": "<absolute project root>",
  "language": "node",
  "port": 3000,
  "installCmd": "",
  "startCmd": "node dist-server/server.mjs",
  "appName": "<short name>",
  "domainPrefix": "<ascii-slug>",
  "userAskedToPublish": true,
  "updateExistingApp": true
}
```

After deploying, verify from the public internet: homepage returns real HTML, `/api/health` returns 200, login with browser-style headers returns 200, a cross-site `Origin` returns 403, and static assets load.

**Gateway cookie trap**: the publish gateway injects its own `__wb_rsc` cookie **before** the app's session cookie. Scripts must parse **all** `Set-Cookie` values and send them together; taking only the first segment causes false 401s.

## Step 4 — data durability after rebuild

Run `scripts/sync-online-to-seed.py` to make `seed-data/` mirror the live file state:
- new files → download body + insert record;
- deleted files → remove record + body;
- archived / restored → sync `archived` flag;
- skip test leftovers; clean orphan records with no body;
- **three safety valves**: skip deletion if any list request failed, if the online list is empty, or if the deletion count exceeds half the snapshot.

It writes `backups/.last-sync.json` with a machine-readable `needsPublish` flag. Republish **only** when it is true.

`scripts/backup-online.py` makes a read-only full snapshot to `backups/live-backup-<timestamp>/`. See `references/data-durability.md` for the complete risk matrix.

## Step 5 — optional scheduled consolidation

If the user wants "upload a file and forget it", create a daily automation that runs backup → sync → republish only when `needsPublish` is true. See `references/automation.md`.

## What to tell the user (honest limits)

- **Safe**: already-consolidated files survive any rebuild.
- **At risk**: files uploaded after the last consolidation but before a rebuild; changed passwords, daily reports, or settings (non-file data is not synced — the account API does not expose password hashes).
- The link is public: warn them to change default passwords.
- Full permanence requires their own server (Plan A) or a managed cloud database.

See `GUIDE.md` for pros/cons, target audience, risk details, and output compatibility.

## Bundled scripts

- `scripts/sync-online-to-seed.py` — mirror live file state into `seed-data/`
- `scripts/backup-online.py` — read-only full snapshot
- `scripts/check-publish.py` — public internet verification incl. browser-style Origin and cookie parsing
- `scripts/publish.config.example` — configuration template

Scripts assume Python 3 and use only the standard library.
