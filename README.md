# MY-AI-Skills

[简体中文](https://github.com/coconut45666-sudo/MY-AI-Skills/blob/main/README.zh-CN.md) · [MIT License](LICENSE)

Two skills for beginners: **turn an AI-made page into a link friends can actually open without setting up Cloudflare**, and **keep an AI from continuing to request model work while it waits for your answers**. Both depend on the capabilities of the agent and its host; try the local examples without a paid service.

## Anchor · A friend can open the link, without Cloudflare setup

You asked an AI to build a site. It shows you `localhost`, a login-only preview or a folder of files; your friend cannot open that. [Anchor](anchor/) tells the agent to find an available publisher (which need not be Cloudflare), prepare only approved public files, and—**with your permission**—publish and check the resulting link as a signed-out visitor. It cannot provide a host, account or public URL by itself.

[![Animated walkthrough: Anchor finds a sharing route without Cloudflare, prepares a website ZIP, rejects a private file, and checks the host link](anchor/docs/anchor-actions.gif)](anchor/README.md)

The animation illustrates the **skill workflow** and replays **actual local packaging results**, not an agent recording or a public deployment. The [sample page](anchor/examples/photo-page/) is the *input*, not proof of Anchor's publishing ability. [Try the checks](anchor/README.md#try-the-checks) or [view the local mobile capture](anchor/docs/photo-page-mobile.png).

## TimeStop · Do not keep requesting tokens while waiting for me

[TimeStop](timestop/) addresses the frustrating loop where an AI asks for your choice but keeps working or asking one question at a time, wasting model requests. It batches the questions and finishes its turn; a compatible synchronous form or application gate can hold **routed** model requests until you answer. This can prevent avoidable *new* token use, but cannot stop thinking or work already in flight or guarantee a zero bill.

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
