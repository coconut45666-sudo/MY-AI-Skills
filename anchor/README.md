# Anchor

**Turn a local website into a link your friends can open.**

[Download Anchor](https://github.com/coconut45666-sudo/MY-AI-Skills/raw/refs/heads/main/anchor/downloads/anchor.zip) · [Install](GUIDE.md) · [Try without installing](GUIDE.md#no-skill-installer) · [Simplified Chinese](https://github.com/coconut45666-sudo/MY-AI-Skills/blob/main/anchor/README.zh-CN.md)

I could get a page running on my computer. The hard part was knowing what a friend would see on theirs. Anchor gives your AI agent a way to check that last step.

<img src="https://raw.githubusercontent.com/coconut45666-sudo/MY-AI-Skills/main/anchor/docs/photo-page-mobile.png" width="340" alt="Mobile browser capture of the bundled Afterglow photo page">

This is a local browser capture of the [sample site](https://github.com/coconut45666-sudo/MY-AI-Skills/tree/main/anchor/examples/photo-page/) with a generated illustrative coast image, **not** a verified public deployment. [See the visitor-check workflow](https://github.com/coconut45666-sudo/MY-AI-Skills/blob/main/anchor/docs/visitor.svg).

**Your host supplies the link.** Anchor includes no hosting. Access, expiry and cost depend on your platform. With only local tools, your agent can prepare a preview, a folder or an upload-ready ZIP.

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
