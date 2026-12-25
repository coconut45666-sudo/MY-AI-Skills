# MY-AI-Skills

[English](README.md) · [MIT 许可证](LICENSE)

我给自己常用的 AI 智能体写了两个技能。看你现在卡在哪一步。

<p>
  <a href="anchor/README.zh-CN.md"><img src="anchor/docs/anchor.svg" width="48%" alt="打开 Anchor 中文介绍"></a>
  <a href="timestop/README.zh-CN.md"><img src="timestop/docs/images/timestop.svg" width="48%" alt="打开时停中文介绍"></a>
</p>

**[Anchor](anchor/README.zh-CN.md) · AI 做好了网页，朋友却打不开？**<br>
本地预览只有自己能看；新手想分享网页，往往卡在 Cloudflare 配置和部署。Anchor 帮你挑出要公开的内容，通过已有托管服务发布（**无需配置 Cloudflare**）、拿到可分享链接，再以访客身份核实能否打开。它本身不提供托管，也不能凭空生成公网链接；没有托管服务时，先做本地预览。[安装 Anchor](anchor/README.zh-CN.md#安装)

<img src="anchor/docs/anchor-sample.zh-CN.gif" width="740" alt="Anchor 示例：访客用无痕浏览器打开 GitHub Pages 链接">

**[时停](timestop/README.zh-CN.md) · 等你回答时，AI 还在跑、还在耗 token？**<br>
需要你拍板时，AI 若继续猜测或调用模型，可能白耗 token，还会做错。时停让它一次问齐关键问题并结束当前轮次，等你答完再在原对话继续；在支持的宿主上，可选拦截机制还能阻止等待期间经它路由的新模型请求。它不能中止已发出的请求，也不保证零费用。[选择安装方式](timestop/GUIDE.zh-CN.md)

<img src="timestop/docs/images/timestop-sample.gif" width="740" alt="时停隔离测试：一次问两题，漏答仍等待，答齐后继续；本地模拟服务">

<details>
<summary><b>拿一张图片，把两个技能串起来试试</b></summary>

保存 [Coast.jpg](https://raw.githubusercontent.com/coconut45666-sudo/coconut45666-sudo/main/art/Coast.jpg)，在能使用这两个技能的对话里附上图片。先发第一句。

> 使用时停。做相册页面前，让我选一张大图还是网格布局，再问我标题。等我答完这两个问题，先不要创建文件。

在同一条消息里答完，再发下一句。

> 用 Anchor 按我选的布局和标题做一个手机上能看的预览。只用 Coast.jpg。告诉我这里有哪些分享方式，先不要发布。

拿到私有预览或本地文件后，核对标题和布局，看看页面里是不是只有你选的那张图。

</details>
