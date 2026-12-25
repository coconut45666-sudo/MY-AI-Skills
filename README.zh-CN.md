# MY-AI-Skills

[English](README.md) · [MIT 许可证](LICENSE)

这两个技能是为新手做的：**不配置 Cloudflare，也能让 AI 寻找朋友真正能打开的网页链接**；**AI 问你问题时，不再一边等一边继续发模型请求、浪费 token**。实际效果取决于宿主的工具与权限，本地示例无需付费服务。

## Anchor · 不配置 Cloudflare，也能把网页分享给朋友

AI 做出网页后却只给你 `localhost`、登录才能看的预览或一个文件夹，朋友仍打不开。[Anchor](anchor/README.zh-CN.md)让智能体先找可用的发布方式（**不要求 Cloudflare**），只打包你允许公开的文件；获得授权后再发布、用未登录访客身份检查链接。它不能凭空提供托管、账号或公网地址。

[![动图演示：Anchor 不依赖 Cloudflare 寻找分享方式、打包网站、拒绝私密文件，并验证托管链接](anchor/docs/anchor-actions.zh-CN.gif)](anchor/README.zh-CN.md)

动图是**技能流程示意**加**实际本地打包脚本结果**，不是智能体或公开部署的录像。[示例网页](anchor/examples/photo-page/)只是*输入*，不能证明 Anchor 的发布能力。[自己复现打包与拦截](anchor/README.zh-CN.md#自己复现检查)，或[查看本地手机预览截图](anchor/docs/photo-page-mobile.png)。

## 时停 · 问我问题时，别继续消耗 token

AI 问你问题时还在继续干活或一道一道追问，就可能白白消耗模型请求。[时停](timestop/README.zh-CN.md)让它一次问齐并结束本轮；兼容的同步表单或应用请求控制器可以在答齐前拦住**经过它们**的新模型请求。这能避免部分新的 token 消耗，不能停止已经发出的推理/调用，也不能承诺账单为零。

[![动图演示：时停一次问两题，缺少答案时拒绝放行，答齐后放行](timestop/docs/images/timestop-actions.zh-CN.gif)](timestop/README.zh-CN.md)

动图重放[文字后备函数](timestop/scripts/questions.py)与[本地请求控制器](timestop/scripts/gate.py)，**不是线上智能体实录**。另一次[隔离 Codex 测试](timestop/docs/TESTING.zh-CN.md)里，表单等待 335 秒期间，本地模拟服务收到零次新增请求。纯文字技能无法保证宿主的其他操作都停止。[亲自试一次提问流程](timestop/README.zh-CN.md#找一条空闲对话试试)。

<details>
<summary><b>拿一张图片，把两个技能串起来试试</b></summary>

保存 [coast.jpg](anchor/examples/photo-page/coast.jpg)，在能使用这两个技能的对话里附上图片。先发第一句。

> 使用时停。做相册页面前，让我选一张大图还是网格布局，再问我标题。等我答完这两个问题，先不要创建文件。

在同一条消息里答完，再发下一句。

> 用 Anchor 按我选的布局和标题做一个手机上能看的预览。只用 coast.jpg。告诉我这里有哪些分享方式，先不要发布。

拿到私有预览或本地文件后，核对标题和布局，看看页面里是不是只有你选的那张图。

</details>
