# MY-AI-Skills

[English](README.md) · [MIT 许可证](LICENSE)

这两个技能是为新手做的：**不配置 Cloudflare，也能让 AI 寻找朋友真正能打开的网页链接**；**AI 问你问题时，不再一边等一边继续发模型请求、浪费 token**。实际效果取决于宿主的工具与权限，本地示例无需付费服务。

## Anchor · 不配置 Cloudflare，也能把网页分享给朋友

AI 做出网页后却只给你 `localhost`、登录才能看的预览或一个文件夹，朋友仍打不开。[Anchor](anchor/README.zh-CN.md)让智能体先找可用的发布方式（**不要求 Cloudflare**），只打包你允许公开的文件；获得授权后再发布、用未登录访客身份检查链接。它不能凭空提供托管、账号或公网地址。

<a href="anchor/README.zh-CN.md"><img src="anchor/docs/anchor-sample.gif" width="420" alt="本地实录：手机视口打开示例网页并点开原图"></a>

这段是**仓库自带网页的本地浏览器实录**，照片能在浏览器打开。它只展示 Anchor 可准备的网页样本，**没有录到技能寻找托管或发布**，也没有生成公网链接；不能证明朋友能访问。[复现本地打包与拦截](anchor/README.zh-CN.md#自己复现检查)。

## 时停 · 问我问题时，别继续消耗 token

AI 问你问题时还在继续干活或一道一道追问，就可能白白消耗模型请求。[时停](timestop/README.zh-CN.md)让它一次问齐并结束本轮；兼容的同步表单或应用请求控制器可以在答齐前拦住**经过它们**的新模型请求。这能避免部分新的 token 消耗，不能停止已经发出的推理/调用，也不能承诺账单为零。

[![真实隔离表单示例：一次提问、漏答仍等待、答齐后继续](timestop/docs/images/timestop-sample.gif)](timestop/README.zh-CN.md)

动图录制的是连接 Codex app-server 与时停 MCP 表单的**本地测试客户端**：漏答时模拟服务没有收到新请求，补齐后才继续。界面不是 Codex 原生界面，也不是线上账号或账单测试；宿主其他操作不受此表单控制。[复现本地示例](timestop/README.zh-CN.md#复现本地表单示例)。

<details>
<summary><b>拿一张图片，把两个技能串起来试试</b></summary>

保存 [coast.jpg](anchor/examples/photo-page/coast.jpg)，在能使用这两个技能的对话里附上图片。先发第一句。

> 使用时停。做相册页面前，让我选一张大图还是网格布局，再问我标题。等我答完这两个问题，先不要创建文件。

在同一条消息里答完，再发下一句。

> 用 Anchor 按我选的布局和标题做一个手机上能看的预览。只用 coast.jpg。告诉我这里有哪些分享方式，先不要发布。

拿到私有预览或本地文件后，核对标题和布局，看看页面里是不是只有你选的那张图。

</details>
