# MY-AI-Skills

[English](README.md) · [MIT 许可证](LICENSE)

这两个技能针对 AI 工作流程里容易失控的两步：**网页链接发出去后别人能否真的打开**，以及**智能体开始执行前，你能否先把决定答齐**。都可以先在本地试用。

## Anchor · 做好网页，还要看朋友能否打开

电脑上能预览，不等于朋友能打开。[Anchor](anchor/README.zh-CN.md) 只准备你选中的文件，协助用已有的托管服务发布，并以访客身份检查。Anchor 不提供托管服务。

<a href="anchor/examples/photo-page/"><img src="anchor/docs/photo-page-mobile.png" width="300" alt="仓库自带的 Afterglow 示例网页在手机浏览器中的真实截图"></a>

[两文件示例](anchor/examples/photo-page/)使用生成的示意海岸图片，在本地就能预览。满意后再[安装 Anchor](anchor/README.zh-CN.md#安装)处理自己的网页。本地截图**不等于**公开链接已验证。

## 时停 · 先答完，再让 AI 动手

智能体常常一道一道问，或者没拿齐选择就开工。[时停](timestop/README.zh-CN.md)把问题一起问，让你一次答完。文字技能让智能体结束当前回复；兼容的同步表单能等必填项齐全后再返回。

<a href="timestop/README.zh-CN.md"><img src="timestop/docs/images/fallback-output.zh-CN.svg" width="640" alt="时停文字后备输出：待答标记、两道问题和一次答齐的说明"></a>

图片排版自[真实文字后备输出](timestop/scripts/questions.py)，不是托管智能体的截图。[选择安装方式](timestop/GUIDE.zh-CN.md)并试着回答两道题。

<details>
<summary><b>拿一张图片，把两个技能串起来试试</b></summary>

保存 [coast.jpg](anchor/examples/photo-page/coast.jpg)，在能使用这两个技能的对话里附上图片。先发第一句。

> 使用时停。做相册页面前，让我选一张大图还是网格布局，再问我标题。等我答完这两个问题，先不要创建文件。

在同一条消息里答完，再发下一句。

> 用 Anchor 按我选的布局和标题做一个手机上能看的预览。只用 coast.jpg。告诉我这里有哪些分享方式，先不要发布。

拿到私有预览或本地文件后，核对标题和布局，看看页面里是不是只有你选的那张图。

</details>
