# MY-AI-Skills

[简体中文](https://github.com/coconut45666-sudo/MY-AI-Skills/blob/main/README.zh-CN.md) · [MIT License](LICENSE)

Two small skills for the parts of an AI workflow that fail at the handoff: **knowing if a visitor can actually open your page** and **getting your decisions before the agent starts work**. Neither requires a paid service to try locally.

## Anchor · See what you can share

A page working on your laptop does not prove a friend can open its link. [Anchor](anchor/) prepares only the files you choose, helps you publish on a host you already have, and checks the result as a visitor. It does not provide hosting.

<a href="anchor/examples/photo-page/"><img src="anchor/docs/photo-page-mobile.png" width="300" alt="Real mobile browser capture of the bundled Afterglow photo-page example"></a>

The [two-file example](anchor/examples/photo-page/) uses a generated illustrative coast image and produces this mobile page. Try it locally, then [install Anchor](anchor/GUIDE.md) to prepare your own site. A screenshot of a local page is **not** proof of a public link.

## TimeStop · Decide before the agent proceeds

Agents often ask one question at a time or start building with missing choices. [TimeStop](timestop/) batches the questions and asks for one complete reply. The text-only skill ends its turn; a compatible synchronous form can hold the tool response until the fields are complete.

<a href="timestop/"><img src="timestop/docs/images/fallback-output.svg" width="640" alt="Output from TimeStop's text fallback: a wait marker, two questions and instructions to reply once"></a>

This is [real text fallback output](timestop/scripts/questions.py), rendered as an image—not a screenshot of a hosted agent. [Choose a setup](timestop/GUIDE.md) and try the two-question example.

<details>
<summary><b>Try them together with one picture</b></summary>

Save [coast.jpg](anchor/examples/photo-page/coast.jpg) and attach it in a chat with both skills available. Send this first.

> Use TimeStop. Before making a photo page, ask me to choose a full photo or grid layout and give you a title. Wait for both answers. Don’t create files yet.

Answer both questions in a single message. Then ask for a preview.

> Use Anchor to make a mobile preview with the layout and title I chose. Use only coast.jpg. Tell me how I could share it from here. Don’t publish anything.

You should have a private preview or local files. Check that the page uses your title and only the photo you chose.

</details>
