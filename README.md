# MY-AI-Skills

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Skills](https://img.shields.io/badge/skills-1-blue.svg)](#skills)

Practical Agent Skills born from real work — the kind you wish you had the first time you hit the problem.

Every skill here is **battle-tested** before it is published, and comes with an honest write-up of what it can and cannot do.

---

## Skills

### [Anchor](Anchor/) — get your local Node app online in minutes, no Cloudflare or server needed

> *Publish it once. Anchor it for good.*

**The problem it solves:** You built a Node + SQLite app that works locally. You want a link that anyone can just click — no Cloudflare account, no credit card, no DNS, no server to maintain — and you do not want uploaded files to disappear when the runtime resets. Anchor is about lowering the barrier: more people should be able to put an idea online quickly and for free. (It also works in mainland China without a VPN — a useful side effect, not the point.)

**What Anchor gives you:**
- A public, clickable URL served by CloudStudio Gateway, reachable in mainland China without a VPN
- A repeatable recipe for the three things that silently break such deployments: filtered build output, gateway `Host` rewriting (the dreaded 403 "untrusted request origin"), and sandbox rebuilds wiping data
- `seed-data/` consolidation so uploaded files become part of the initial snapshot
- Read-only backup + optional scheduled consolidation, with safety valves against mass deletion
- An honest risk matrix: exactly which data survives a rebuild and which does not

**Who it is for:** anyone with a working Node + SQLite app who wants a shareable link fast — students, indie makers, hobbyists, small teams; people who want to avoid account/credit-card/DNS setup; anyone burned by Cloudflare Workers complexity or access issues.

**Not for:** static single-page sites, production systems needing guaranteed durability, or projects with external databases.

📖 [Complete English guide](Anchor/GUIDE.md) — advantages, limitations, target audience, step-by-step usage, output compatibility, and detailed reset-risk analysis.
📄 [Skill definition](Anchor/SKILL.md) · 🧰 [Bundled scripts](Anchor/scripts/)

---

## How to use a skill from this repo

1. Download or clone this repository.
2. Copy the skill folder (for example `Anchor/`) into your Agent's skills directory (commonly `~/.workbuddy/skills/` or `~/.claude/skills/`).
3. The `SKILL.md` at the root of that folder is what the Agent loads automatically.
4. That is it — start a conversation and describe what you want in plain language.

---

## Design principles

- **Real problems only.** If I have not hit the problem myself, I do not publish a skill for it.
- **Honest limitations.** Every skill states what it cannot do and what can still go wrong.
- **Self-contained.** Scripts use only standard libraries; no surprise dependencies.
- **English-first.** README, SKILL.md, and references are written in English so anyone can use them.

---

## License

MIT. See each skill folder for details. Feel free to use, adapt, and share — a star or an issue with feedback is always appreciated.

---

*Skills reflecting ideas and lessons from real work. Hope they save you some time.*
