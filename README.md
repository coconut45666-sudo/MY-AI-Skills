# MY-AI-Skills

[简体中文](https://github.com/coconut45666-sudo/MY-AI-Skills/blob/main/README.zh-CN.md) · [MIT License](LICENSE)

Two skills I use with AI agents. Pick the part of the job you want help with.

<p>
  <a href="anchor/"><img src="anchor/docs/anchor.svg" width="48%" alt="Open Anchor"></a>
  <a href="timestop/"><img src="timestop/docs/images/timestop.svg" width="48%" alt="Open TimeStop"></a>
</p>

**[Anchor](anchor/) · Your AI built a site. How can a friend actually open it?**<br>
A local preview works for you, not your friend; setting up Cloudflare can stop a beginner before they ever share the page. Anchor helps you choose what to make public, use a host you already have **without configuring Cloudflare**, get a shareable link and check it as a visitor. It does not provide hosting or invent a public URL; without a host, start with a local preview. [Install Anchor](anchor/GUIDE.md)

<img src="anchor/docs/anchor-sample.gif" width="740" alt="Anchor sample: GitHub Pages URL opened by an unsigned-in visitor">

**[TimeStop](https://github.com/coconut45666-sudo/MY-AI-Skills/tree/main/timestop) · Why spend tokens while waiting for your answer?**<br>
When the agent needs your decision, guessing ahead or making more model requests can waste tokens and produce the wrong result. TimeStop groups the blocking questions and ends the turn until you answer, then resumes in the same chat. On a supported host, its optional gate can block new requests routed through it while waiting; it cannot cancel an already-issued request or guarantee zero charges. [Choose a setup](https://github.com/coconut45666-sudo/MY-AI-Skills/blob/main/timestop/GUIDE.md)

<img src="timestop/docs/images/timestop-sample.gif" width="740" alt="TimeStop isolated sample: two questions, partial answer waits, complete answer continues; scripted local provider">

<details>
<summary><b>Try them together with one picture</b></summary>

Save [Coast.jpg](https://raw.githubusercontent.com/coconut45666-sudo/coconut45666-sudo/main/art/Coast.jpg) and attach it in a chat with both skills available. Send this first.

> Use TimeStop. Before making a photo page, ask me to choose a full photo or grid layout and give you a title. Wait for both answers. Don’t create files yet.

Answer both questions in a single message. Then ask for a preview.

> Use Anchor to make a mobile preview with the layout and title I chose. Use only Coast.jpg. Tell me how I could share it from here. Don’t publish anything.

You should have a private preview or local files. Check that the page uses your title and only the photo you chose.

</details>
