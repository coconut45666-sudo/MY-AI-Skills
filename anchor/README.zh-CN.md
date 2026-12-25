# Anchor

**把电脑上能看的网页，变成朋友也能打开的链接。**

[下载 Anchor](https://github.com/coconut45666-sudo/MY-AI-Skills/raw/refs/heads/main/anchor/downloads/anchor.zip) · [安装](#安装) · [English](README.md)

我用 AI 做网站时，在自己电脑上看到页面并不难。麻烦的是把链接发过去以后，朋友到底能看到什么？Anchor 把这一步也交给 AI 检查。

<img src="docs/photo-page-mobile.png" width="340" alt="仓库自带的 Afterglow 示例网页在手机浏览器中的截图">

这张图是使用生成的示意海岸图片制作的[示例网页](examples/photo-page/)的**本地浏览器截图**，不是对公网链接的验证。[查看访客检查流程](docs/visitor.zh-CN.svg)。

**链接由托管服务提供。** Anchor 本身不提供服务器。谁能看、能用多久、是否收费，都取决于所用平台。只有本地工具时，可以先拿到预览、网站文件夹或待上传的 ZIP。

## 安装

用智能体的技能导入功能选择下载的 ZIP，或解压后把整个 `anchor/` 放入项目的技能目录。重新加载后，确认能找到 `anchor/SKILL.md`。[查看各工具的安装路径](GUIDE.md#install-the-standard-skill)

没有技能安装入口，也可以把 [SKILL.md](SKILL.md) 和用到的参考文件交给能处理文件的 AI。它能做什么仍取决于现有工具和权限。

## 用一张图试试

保存 [coast.jpg](examples/photo-page/coast.jpg) 或选一张自己的照片，附在对话里，先发这段话。

> 用 Anchor 做一个适合手机看的《海边的傍晚》页面，只用我附上的这张图。先给我私下预览，告诉我如果分享，谁能打开。暂时别发布。

不装技能也能复现：在仓库根目录执行 `python3 -m http.server 8000 --directory anchor/examples/photo-page`，打开 `http://localhost:8000/`。Anchor 的可选打包与验证脚本需要 Python 3.11 或更新版本；HTML 页面本身不需要 Python。[查看完整的两文件示例](examples/photo-page/)。

确认满意，而且愿意公开，再单独授权发布。

> 用我已有的托管服务发布刚才确认的页面。不要注册账号或开通付费方案。检查未登录的访客能不能加载照片。验证不了就告诉我原因。

**自己也试一次。** 用浏览器的无痕窗口打开链接，点开照片。首页能进，图片仍然可能打不开，或者跳到登录页。

<details>
<summary><b>只有临时预览链接怎么办？</b></summary>

沙箱链接可能过期、要求登录，或随会话结束而失效。记得另存网站文件。如果要上传到静态托管服务，请用根目录有 `index.html` 的网站 ZIP。下载的 `anchor.zip` 装的是给 AI 的指令。

[选择发布方式](references/publishing.md) · [准备网站文件](references/publish-adaptations.md)

</details>

## 更新前，记得第四张照片

网站发布时有三张照片，后来你在线上传了第四张。沙箱重置后，链接可能照样能打开，页面却只剩下最初的三张。请独立备份原件，更新前先说一句。

> 用 Anchor 检查最近上传的文件能不能从备份恢复。备份不完整就停下，先别更新网站。

[备份与恢复](references/data-durability.md) · [技能指令](SKILL.md)
