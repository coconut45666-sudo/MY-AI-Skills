# MY-AI-Skills

[简体中文](https://github.com/coconut45666-sudo/MY-AI-Skills/blob/main/README.zh-CN.md) · [MIT License](LICENSE)

Two small skills for the parts of an AI workflow that fail at the handoff: **knowing if a visitor can actually open your page** and **getting your decisions before the agent starts work**. Neither requires a paid service to try locally.

## Anchor · From selected files to a safe shareable bundle

A local screenshot only proves the page renders on your machine. [Anchor](anchor/) helps an agent check which files may be published, prepare a verified ZIP, and—**only with your approval and a host you already use**—check the resulting link as a signed-out visitor. It does not host anything itself.

[![Animated replay: Anchor stages two approved files into a website ZIP, then refuses a private .env file](anchor/docs/anchor-actions.gif)](anchor/README.md)

The animation replays the **actual local packaging helper**, not a recording of an agent or a public deployment. The [sample page](anchor/examples/photo-page/) is the *input*, not proof of Anchor's publishing ability. [Try the checks](anchor/README.md#try-the-checks) or [view the local mobile capture](anchor/docs/photo-page-mobile.png).

## TimeStop · Collect decisions before work continues

[TimeStop](timestop/) asks related questions together. The text-only skill ends its turn; the optional application gate can refuse new model requests **routed through it** until all required answers are valid.

[![Animated replay: TimeStop asks two questions, rejects an incomplete answer, and accepts a complete one](timestop/docs/images/timestop-actions.gif)](timestop/README.md)

The animation replays the [fallback function](timestop/scripts/questions.py) and [local gate](timestop/scripts/gate.py); it is **not** a live agent recording. In a separate [isolated Codex test](timestop/docs/TESTING.md), a form wait of 335 seconds produced zero new requests at the scripted local provider. A text skill alone cannot guarantee that other host actions stop. [Try the two-question flow](timestop/README.md#try-it-in-an-idle-chat).

<details>
<summary><b>Try them together with one picture</b></summary>

Save [coast.jpg](anchor/examples/photo-page/coast.jpg) and attach it in a chat with both skills available. Send this first.

> Use TimeStop. Before making a photo page, ask me to choose a full photo or grid layout and give you a title. Wait for both answers. Don’t create files yet.

Answer both questions in a single message. Then ask for a preview.

> Use Anchor to make a mobile preview with the layout and title I chose. Use only coast.jpg. Tell me how I could share it from here. Don’t publish anything.

You should have a private preview or local files. Check that the page uses your title and only the photo you chose.

</details>
