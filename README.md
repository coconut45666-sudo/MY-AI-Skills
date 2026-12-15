# MY-AI-Skills

## [Anchor](anchor/) · Share a website with a link

**把你做的网站，变成朋友点得开的链接。** 从一句话做个作品集，或把已有的本地网站发给别人看。

[下载 WorkBuddy 技能包 / Download ZIP](https://github.com/coconut45666-sudo/MY-AI-Skills/raw/refs/heads/main/packages/anchor-workbuddy.zip) · [English](#english) · [Guide](anchor/GUIDE.md) · [MIT](LICENSE)

我和 AI 一起做网站时碰到过一个小问题。自己电脑上看着挺好，发给朋友，对方却打不开。原来我发的是本地地址。后来我把在 WorkBuddy 上发布网站时踩过的坑整理成了 Anchor。

### 第一次用

1. 下载上面的 ZIP，不用解压。在 WorkBuddy 里打开 **专家·技能·连接器 → 技能 → 添加技能 → 上传技能**，选中这个文件。
2. 新建对话，告诉它你想做什么。如果已经写好了网站，先选中项目文件夹。
3. 满意后再让它发布。拿到链接后，用手机或无痕窗口试着点开一张图片或一个文件。

**还没有网站？**

> 用 Anchor 帮我做一个手机上也好看的摄影作品集，先用我选的三张照片，在本地预览，暂时别发布。

**已经做好了？**

> 用 Anchor 把这个网站发布到 WorkBuddy，给我一个可以发给朋友的链接。帮我检查访客能不能打开图片，别把其他文件传上去。

### 能做什么，有什么限制？

| 你想做的事 | Anchor 会怎么处理 |
| --- | --- |
| 作品集、活动页、课程展示 | 优先做成静态页面，连同你选好的图片、附件一起发布。 |
| 需要登录、提交内容或上传文件的小工具 | 检查能否用一个端口运行 Node.js 服务，并区分谁可以看、谁可以改。 |
| 更新已经有人在用的网站 | 先确认数据存在哪里，检查备份能不能恢复，再准备更新。 |

**需要 WorkBuddy 对应的发布能力。** 可以用平台提供的链接，无需自己注册 Cloudflare、买服务器或域名。实际额度和费用以你的 WorkBuddy 账号为准。

> **链接还在，照片也可能没了。** 比如你先发布了一个空相册，再在线上传十张照片。如果照片只存在沙盒里，更新网站或沙盒重建后，相册可能回到上次成功发布的快照，也就是空相册。重要文件请另外保存。适合个人作品和演示，不建议用这套沙盒存储方案承载关键业务。

### English

I built Anchor after sending a friend a link that only worked on my own computer. It helps you create a small site or share an existing one through WorkBuddy. You can use the platform's link without signing up for Cloudflare, renting a server or buying a domain. Access, quotas and pricing depend on your WorkBuddy account.

1. [Download the ZIP](https://github.com/coconut45666-sudo/MY-AI-Skills/raw/refs/heads/main/packages/anchor-workbuddy.zip). In WorkBuddy, choose **Skills → Add Skill → Upload Skill**. Start a new conversation and select your project if you have one.
2. Ask *“Use Anchor to make a portfolio with my three photos. Show me a local preview first.”*
3. When ready, ask *“Publish it through WorkBuddy and check that a visitor can open the photos.”* Try it in a private window or on another device.

Use lightweight publishing for static pages or Publish App (sites) for compatible single-port Node.js apps. **A fresh sandbox can start from the last successfully published snapshot.** Later uploads stored only on its disk can disappear. Keep independent copies. This workflow is best for demos and personal projects.

[Skill source](anchor/SKILL.md) · [Update and recovery guide](anchor/references/data-durability.md) · [Build and test](tools/README.md) · [WorkBuddy installation](https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market) · [Website publishing](https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/App-Publishing/Web-App)
