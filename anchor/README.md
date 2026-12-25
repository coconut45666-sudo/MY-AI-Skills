# Anchor

**Help a beginner share an AI-made website without setting up Cloudflare.**

[Download Anchor](https://github.com/coconut45666-sudo/MY-AI-Skills/raw/refs/heads/main/anchor/downloads/anchor.zip) · [Install](GUIDE.md) · [Try without installing](GUIDE.md#no-skill-installer) · [Simplified Chinese](https://github.com/coconut45666-sudo/MY-AI-Skills/blob/main/anchor/README.zh-CN.md)

An AI can build a site and show you `localhost` or a private preview—but your friends still have no link they can open. Anchor guides the agent to find an available sharing route without requiring a Cloudflare account, prepare the public files, ask before publishing, and check the actual visitor experience.

![Animated walkthrough: a beginner asks for a shareable site without Cloudflare; Anchor checks a publisher, packages approved files, rejects .env and verifies the host link](docs/anchor-actions.gif)

The animation **illustrates the agent workflow** and replays the **local packaging helper** results; it is not an agent session or public deployment. It shows a verified two-file ZIP and a rejected `.env` file. The [mobile capture](https://github.com/coconut45666-sudo/MY-AI-Skills/blob/main/anchor/docs/photo-page-mobile.png) is only a browser view of the [sample input page](https://github.com/coconut45666-sudo/MY-AI-Skills/tree/main/anchor/examples/photo-page/), not evidence of visitor access. [See the visitor-check workflow](https://github.com/coconut45666-sudo/MY-AI-Skills/blob/main/anchor/docs/visitor.svg).

**Your host supplies the link.** Anchor includes no hosting. Access, expiry and cost depend on your platform. With only local tools, your agent can prepare a preview, a folder or an upload-ready ZIP.

## Try the checks

With Python 3.11+ and the [repository photo page](https://github.com/coconut45666-sudo/MY-AI-Skills/tree/main/anchor/examples/photo-page/), run the staging helper on a copy of that page and supply a JSON public-file list containing `index.html` and `coast.jpg`:

```sh
python3 anchor/scripts/stage-site.py static PUBLIC_DIR NEW_OUTPUT --public-list APPROVED.json --zip SITE.zip
```

A successful run reports `staged: true`, `files: 2`, `zipCreated: true`; the ZIP contains just `index.html` and `coast.jpg`. Add `.env` to `PUBLIC_DIR` and rerun with **new output names**: the helper stops with `Private or unsupported file in selected content` and creates no ZIP. This is a local safety check, **not** a guarantee that the published link works for a signed-out visitor. [Full packaging rules](references/publish-adaptations.md).

## Try it with one photo

Save [coast.jpg](https://raw.githubusercontent.com/coconut45666-sudo/MY-AI-Skills/main/anchor/examples/photo-page/coast.jpg) or choose your own photo. Attach it to your agent and ask for a preview.

> Use Anchor to make a mobile-friendly page titled Afterglow. Include only the photo I attached. Show me a private preview and tell me who could open a shared link. Don’t publish yet.

Want to reproduce the sample without an agent? Run `python3 -m http.server 8000 --directory anchor/examples/photo-page` from the repository root, then open `http://localhost:8000/`. Python 3.11+ is required for Anchor’s optional staging and verification scripts; the HTML page itself needs no Python. [Browse the complete two-file example](https://github.com/coconut45666-sudo/MY-AI-Skills/tree/main/anchor/examples/photo-page/).

Happy with it? If you want a public link, give a separate instruction.

> Publish the reviewed page using my existing host. No new accounts or paid plans. Check that a signed-out visitor can load the photo. If you can’t verify that, tell me why.

**Check it yourself.** Open the link in a private window. Tap the photo. A working home page can still hide a broken image or a login prompt.

<details>
<summary><b>What if I only have a temporary preview?</b></summary>

A sandbox link can expire, require login or stop when a session ends. Ask for a copy of the site. For a static host, upload the site ZIP with `index.html` at the root. The `anchor.zip` you installed contains instructions for your agent.

[Compare publishing options](references/publishing.md) · [Prepare files](references/publish-adaptations.md)

</details>

## Before updating a live site

You published three photos and added a fourth online. A reset can restore the original three while the link still works. Keep an independent backup.

> Use Anchor to verify that my latest uploads can be restored before updating anything. Stop if the backup is incomplete.

[Backup and recovery](references/data-durability.md) · [Agent instructions](SKILL.md)
