# MY-AI-Skills

[简体中文](https://github.com/coconut45666-sudo/MY-AI-Skills/blob/main/README.zh-CN.md) · [MIT License](LICENSE)

Two skills for beginners: **turn an AI-made page into a link friends can actually open without setting up Cloudflare**, and **keep an AI from continuing to request model work while it waits for your answers**. Both depend on the capabilities of the agent and its host; try the local examples without a paid service.

## Anchor · A friend can open the link, without Cloudflare setup

You asked an AI to build a site. It shows you `localhost`, a login-only preview or a folder of files; your friend cannot open that. [Anchor](anchor/) tells the agent to find an available publisher (which need not be Cloudflare), prepare only approved public files, and—**with your permission**—publish and check the resulting link as a signed-out visitor. It cannot provide a host, account or public URL by itself.

<a href="anchor/README.md"><img src="anchor/docs/anchor-sample.gif" width="420" alt="Actual local sample: open the photo page in a mobile browser and tap the full-size image"></a>

A **recording of the bundled page running locally**: the photo opens in the browser. This is a sample of the page Anchor can prepare, **not** a recording of the skill finding a host or publishing it. No public link was created; it does not prove that a friend can access the page. [Try local staging and rejection checks](anchor/README.md#try-the-checks).

## TimeStop · Do not keep requesting tokens while waiting for me

[TimeStop](timestop/) addresses the frustrating loop where an AI asks for your choice but keeps working or asking one question at a time, wasting model requests. It batches the questions and finishes its turn; a compatible synchronous form or application gate can hold **routed** model requests until you answer. This can prevent avoidable *new* token use, but cannot stop thinking or work already in flight or guarantee a zero bill.

[![Actual isolated TimeStop form sample: two questions, missing title, then continued work](timestop/docs/images/timestop-sample.gif)](timestop/README.md)

The recording uses a **local test client** connected to Codex app-server and TimeStop's MCP form. One question is left blank; no new scripted-provider request arrives until the missing answer is given. It is not native Codex UI or a live account/billing measurement, and it does not control unrelated host actions. [Reproduce the test](timestop/README.md#reproduce-the-local-form-sample).

<details>
<summary><b>Try them together with one picture</b></summary>

Save [coast.jpg](anchor/examples/photo-page/coast.jpg) and attach it in a chat with both skills available. Send this first.

> Use TimeStop. Before making a photo page, ask me to choose a full photo or grid layout and give you a title. Wait for both answers. Don’t create files yet.

Answer both questions in a single message. Then ask for a preview.

> Use Anchor to make a mobile preview with the layout and title I chose. Use only coast.jpg. Tell me how I could share it from here. Don’t publish anything.

You should have a private preview or local files. Check that the page uses your title and only the photo you chose.

</details>
