---
name: anchor
description: "Create a small website from an idea, share a local project through an available publisher, or update a hosted demo without losing uploads. Use for requests like 'make a site I can send to friends', 'publish my portfolio without buying a domain', 'why does my link only work for me?' or 'save my uploads before redeploying'. Check the actual audience and lifetime of the link."
license: MIT
metadata:
  author: coconut45666-sudo
  version: "2.1.0"
  tags: "agent-skills, codex, claude-code, gemini-cli, github-copilot, opencode, cursor, website-deployment"
---

# Anchor

Help the user put a working website in someone else's hands. Use their language. Handle technical steps for them. The host supplies the link and storage. Check what this session can actually do.

## 1. Identify the goal and available tools

- Separate building, local preview, temporary sharing, first publication and updating an existing site. A preview request alone gives no permission to publish or expose a port.
- Determine the audience. Anyone with the link, signed-in teammates and named users have different access requirements. For updates, identify the existing site and preserve its access settings.
- Inspect the available tools, connections, project configuration and runtime. Use the host's current tool descriptions and supported inputs. A skill name, an installed CLI or a URL in a log alone does not prove hosting or visitor access.

## 2. Choose a route that fits

Honor the user's approved target and budget. Prefer an existing capability that needs no new signup or billing. See [publishing options](references/publishing.md) for examples.

| Available capability | Action |
| --- | --- |
| Built-in site or artifact publisher | Build in its supported format. Check sharing scope, dependencies and storage before using the platform's publish action. |
| Authorized deployment integration, CLI or existing project pipeline | Verify the connected account, target, build inputs, supported runtime and whether the action replaces a live version. Use only reviewed inputs. |
| Temporary hosted preview | Use only for an acceptable temporary demo. Determine who can open it and when it stops working. Never silently expose a local development service. |
| Local execution or file generation only | Provide a working preview and a clean folder or upload-ready ZIP if possible. State which hosting capability is missing. Never invent a link. |

If the user wants an anonymous or durable link and only a restricted or temporary option exists, explain the gap before sharing. Do not change providers, publish source code, create accounts, broaden access or incur charges without authorization.

## 3. Build and protect the content

For a portfolio, event page or small gallery, start with a static site and relative asset paths. Keep an existing app's stack when supported. Sign-in, submissions and shared uploads need suitable server-side or platform services. Browser storage alone does not share data across devices.

- For a selection like “only these three photos”, start with a clean public folder. Check all included files against the approved list, including assets the page never links to. Keep viewing, uploading and deleting permissions separate.
- Keep credentials, `.env`, `publish.config`, private exports and backups out of Git and public bundles. Only public settings belong in `env.config`. Use the host's private secret mechanism. Stop if required secrets cannot be supplied safely.
- Before replacing a site with changing data, follow [the recovery checklist](references/data-durability.md). Identify what a reset would erase, export using the app's supported process, verify completeness independently and test restoration. Preserve the last verified copy. Stop on incomplete backup, failed sync or unresolved loss risk. For recurring updates requested by the user, see [the run checks](references/automation.md).

## 4. Prepare and test

Use [the packaging guide](references/publish-adaptations.md) for local files. If available, Python 3.11+ can run these optional commands relative to the installed skill directory. Use absolute input and output paths.

- Static files — `python scripts/stage-site.py static PUBLIC_DIR NEW_DIR --zip SITE.zip`
- Prebuilt Node layout — `python scripts/stage-site.py node PROJECT NEW_DIR`
- For an approved set of public files add `--public-list APPROVED.json`. Both basic commands omit runtime data. Use the verified snapshot workflow for an app that restores from a seed.

With no shell, use the native preview and publishing controls. For another stack use its supported build and deployment format. Test the actual output, asset paths, downloads, mobile layout and any applicable login or restore flow. State which checks were unavailable.

## 5. Publish and verify

Only act on explicit publication authorization for this audience and target. Use the reviewed version. Stop on failed or ambiguous results and investigate before retrying.

Open the returned URL in a fresh visitor session or use an authorized account matching the intended audience. Check the page, an image or download, a deep-link refresh and any applicable private access restrictions. A successful owner preview or HTTP 200 on a login screen does not prove visitor access.

Report the real URL or local artifact, who can open it, what you verified and any expiration, running-session or reset risk. Call out unverified access. Never promise free hosting, universal reachability or permanent storage.
