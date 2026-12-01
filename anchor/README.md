# Anchor — why this skill exists

*Publish it once. Anchor it for good.*

## In one sentence

Turn a Node + SQLite site that runs on your laptop into a public URL that anyone in mainland China can open — and make its data survive sandbox resets.

## Why not an off-the-shelf solution (GitHub research, 2026-11-30)

| Existing option | Why it does not fit |
| --- | --- |
| `html-deploy` / `edgeone` / `pagepub` | Single static HTML only; no Node server or SQLite |
| `publish` (yc-software/qm) | Explicitly "No public URL", scope-bound, different `apps` tool |
| `neynar-deploy` / `vercel-deploy` / `netlify-deploy` | Stateless Vite/Next/Hono targets; no local SQLite or file storage |
| `PinMe` | Built on **Cloudflare Workers + D1** — the exact thing to bypass; requires rewriting the app |
| `node-deploy` / generic `deploy` | Build/start commands only; no fix for filtered artifacts, gateway host rewriting, or data rebuilds |

Conclusion: **no existing skill covers "bypass Cloudflare + clickable in mainland China + data survives rebuild"**, so **Anchor** was created.

See [GUIDE.md](GUIDE.md) for the full English guide: advantages, disadvantages, target audience, usage, output compatibility, and detailed reset risks.

## What "bypass Cloudflare" means here

The original platform was a Cloudflare Workers app with unstable mainland access. This skill publishes a self-contained Node service through WorkBuddy's "Publish App" capability; the live domain is served by `CloudStudio Gateway` (Tencent Cloud Studio).

```bash
curl -s -I https://<your-domain>/ | grep -i '^server:'
# Server: CloudStudio Gateway  <- not cloudflare
```

There is no runtime Cloudflare dependency in the source; the word appears only in watermark scanners and smoke tests as whitelist text.

## The three real problems this skill solves

1. **Publish sandbox filters build output.** `dist/` filtered → homepage 503; `data-runtime/` filtered → empty database; `.env` filtered by `.gitignore` → lost secrets. Fix: ship `public-web/`, `seed-data/`, `env.config` copies with startup auto-restore.
2. **Gateway rewrites `Host` → login 403.** Browser `Origin` never matches the server-computed origin ("untrusted request origin"). Fix: forwarded headers + `PUBLIC_ORIGIN` + trusted-origin whitelist, plus mandatory verification with a real `Origin`.
3. **Sandbox rebuild loses data.** The runtime disk is replaced. Fix: consolidate into `seed-data/` + republish + optional scheduled consolidation, with honest disclosure of what remains unprotected.

## When a reset happens (must be disclosed to users)

| Situation | Reset? | Notes |
| --- | --- | --- |
| Republish / update live | Yes | Runtime disk restored from the new publish package |
| Delete the application | Yes, permanent | Data unrecoverable — export first |
| Platform maintenance / resource recycling / migration | Possible, timing unknown | No public schedule |
| Daily visits, multi-user login, uploads/downloads | No | Ordinary reads and writes |
| Closing the browser, shutting down the PC, switching devices | No | Server-side state is unaffected |

After consolidation, **file-type data survives rebuilds**; **files uploaded the same day but not yet consolidated**, and **changed passwords / daily reports / settings** can still revert to the initial state. Full permanence requires your own server (Plan A) or a managed cloud database.

## Prerequisites

- Project is a single-port HTTP service using only SQLite + local files; no MySQL/Redis/external dependencies.
- WorkBuddy "Publish App" (sites) capability is available.
- Node 22.5+ (built-in `node:sqlite`).
- Python 3 (scripts use only the standard library).

## Bundled files

- `SKILL.md` — main workflow and decision rules
- `GUIDE.md` — complete English guide (pros/cons, audience, usage, compatibility, reset risks)
- `references/publish-adaptations.md` — publish adaptation code patterns
- `references/data-durability.md` — data durability and reset risk matrix
- `references/automation.md` — scheduled consolidation
- `scripts/backup-online.py` — read-only full backup
- `scripts/sync-online-to-seed.py` — file-state consolidation with safety valves
- `scripts/check-publish.py` — public verification incl. browser Origin and cookie parsing
- `scripts/publish.config.example` — configuration template
