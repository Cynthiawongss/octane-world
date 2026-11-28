# Octane World

[English](README.md) · 简体中文

在同一个 Discord 讨论串里，请 ClaudeCode 审设计、Codex 给出验收方法，再请 Grok 从初次使用者的角度提意见。需要谁的判断，就在对话里 @ 谁。

![Octane World 封面，包含 Discord、Claude、Codex 和 Grok 的图标](assets/hero.png)

## 配置成功时，能看到什么？

本机配置程序逐个核对了 Bot 身份，并检查它们能看到指定频道。下面摘取的是当时两次配置的结果行。ClaudeCode 负责产品与 UI/UX，Codex 负责执行，Grok 负责前台、调研与用户反馈。

![本机终端里的三项中文配置结果，已隐去旧昵称和频道名](assets/setup-zh.png)

### Grok Bot 里的中文对话

配置调研例程时，用户要求它只在 webhook 事件到来时运行。下图保留了原生 Grok Bot 中的提问和回答。Grok 回复例程已启用，且没有设置时间表。这里确认的是例程设置，自动把 GitHub 议题评论送回 Discord 还需要单独测试。

![Grok Bot 中文聊天节选，用户设置事件触发方式，Grok 回复例程已启用](assets/grok-routine-zh.png)

另一次链接测试中，Grok 报出了公开示例页的标题、工具名称和来源。想知道某个 Bot 能否读你发的链接，可以用同样的方式请它返回这三项。

![Grok Bot 中文回复中的网页标题、抓取工具与公开来源](assets/grok-web-zh.png)

在英文演示里，三者共同评审一个导出按钮。ClaudeCode 建议写成 “Download CSV”，Codex 给出验收方法，Grok 指出导出范围可能让人困惑。这次 Grok 的原生回复由人工转发到 Discord。[查看英文对话截图](assets/discord-review.png)

## 它们怎么连在一起

Developer Portal 里的每个应用对应一个 Bot 身份。把它安装到 Discord 服务器，再给它文字频道的访问权限。运行在主机上的程序收到 @ 后调用模型。昵称和头像决定你在聊天里看到谁，工作区里的角色说明决定程序收到任务后按什么分工处理。

![从左到右查看三种 Bot 身份、各自的服务，以及消息如何回到 Discord](assets/workbench-map-zh.png)

## 搭建自己的工作台

1. 准备一个允许你安装 Bot 的 Discord 服务器、一台装有 Docker Compose 和 Python 的主机，以及要用于 Claude Code 和 Codex 的账号。若要开通 Grok 路线，还需要已有的 Grok Bot 例程，以及允许该例程在议题下发表评论的 GitHub 仓库。
2. 在仓库根目录运行下面两行，把 skill 安装到自己的 Codex 技能目录。在新会话里请它帮你搭建 ClaudeCode、Codex 和 Grok 共用的 Discord 频道。也可以直接按[搭建步骤](skills/octane-world/SKILL.md)操作。

   ```sh
   mkdir -p ~/.codex/skills
   cp -R skills/octane-world ~/.codex/skills/
   ```

3. 按提示在主机上输入三个 Bot 的 Token，校验身份，再分别登录 Claude Code 和 Codex。它们各自使用所在运行环境的模型设置。想确认某个 Bot 能否访问外部链接，可以请它打开一个公开网页，报出标题和实际用到的工具。
4. 在频道里逐个 @ 测试。需要 Grok 自动回传时，按[例程与议题配置说明](skills/octane-world/references/grok.md)操作，用一个真实测试议题确认回复能回到发起请求的讨论串。

同一服务器里再开一个文字频道，只需给 Bot 相应权限，并把频道 ID 加入服务的允许列表。换到另一台 Discord 服务器时，将应用安装到那里，再为那台服务器及其频道单独配置运行环境。
