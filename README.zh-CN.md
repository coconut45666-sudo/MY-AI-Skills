# MY-AI-Skills

[English](README.md) · [MIT 许可证](LICENSE)

这两个技能针对 AI 工作流程里容易失控的两步：**网页链接发出去后别人能否真的打开**，以及**智能体开始执行前，你能否先把决定答齐**。都可以先在本地试用。

## Anchor · 先检查，再打包和分享

网页在自己电脑上能打开，不等于别人能看到。[Anchor](anchor/README.zh-CN.md)协助智能体筛选允许公开的文件、准备验证过的网站 ZIP；**获得你的发布授权且已有托管平台时**，再检查未登录访客能否打开链接。它本身不提供托管。

[![动图演示：Anchor 将两份获准公开的文件打包为网站 ZIP，并拒绝混入的私密 .env 文件](anchor/docs/anchor-actions.zh-CN.gif)](anchor/README.zh-CN.md)

动图重放的是**实际本地打包脚本的结果**，不是智能体或公开部署的录像。[示例网页](anchor/examples/photo-page/)只是*输入*，不能证明 Anchor 的发布能力。[自己复现打包与拦截](anchor/README.zh-CN.md#自己复现检查)，或[查看本地手机预览截图](anchor/docs/photo-page-mobile.png)。

## 时停 · 决定答齐，才能继续

[时停](timestop/README.zh-CN.md)让智能体一次问齐相关问题。纯文字技能让本轮回复结束；可选的应用请求控制器则能在答案齐全之前拒绝**经过它**的新模型请求。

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
