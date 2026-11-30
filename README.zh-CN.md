# Octane World

[English](README.md) · 简体中文

在同一个 Discord 讨论串里，请 ClaudeCode 审设计、Codex 给出验收方法，再请 Grok 从初次使用者的角度提意见。需要谁的判断，就在对话里 @ 谁。

![Octane World 封面，包含 Discord、Claude、Codex 和 Grok 的图标](assets/hero.png)

## 配置成功时，能看到什么？

本机配置程序逐个核对了 Bot 身份，并检查它们能看到指定频道。下面摘取的是当时两次配置的结果行。这里的分工只是作者的一种设定：ClaudeCode 负责产品与 UI/UX，Codex 负责执行，Grok 负责前台、调研与用户反馈。你可以按自己的需要重新分配，见[自定义角色](#自定义角色)。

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

### 自定义角色

搭建程序不会把某个 Bot 绑死在某个岗位上。示例里 ClaudeCode 管产品和设计评审、Codex 执行、Grok 做前台调研和反馈；你也可以让 Codex 当评审、只给 Grok 一个角色或五个角色，或者全部改名。

| 想改什么 | 在哪里改 |
| --- | --- |
| ClaudeCode 或 Codex 收到任务后按什么职责处理 | 搭建时加 `--claude-role` / `--codex-role`，或之后编辑各自目录里的 `AGENTS.md` / `CLAUDE.md` |
| Grok 有哪些角色、@Grok 后面写什么词 | `grok-routing.json` 里的 `hooks` 和 `aliases` |
| 群里显示的名字和职能 | Developer Portal 的 Bot 页面；不用重新输入 Token 或登录 |

### 三组容易混淆的概念

| 容易混在一起的 | 分别是什么 | 怎样算成功 |
| --- | --- | --- |
| 应用名／群内显示名 | Developer Portal 里的应用名是身份本身；群里的昵称和头像只决定别人看到什么。改名不需要重新输入 Token，也不用重新登录模型。 | 成员列表里出现新名字。 |
| Bot Token／模型登录 | Token 向 Discord 证明“这条消息是哪个 Bot 发的”；模型登录让程序能调用 Claude 或 Codex。两者缺一不可。 | 配置脚本打印 `verified`；容器日志里显示已登录。 |
| 在线／能回复／已交付 | 绿点只说明网关连上了；有回复说明模型跑起来了；对 Grok 来说，已交付指匹配的 GitHub 评论回到了最初的讨论串。 | 三项分别验证。 |

## 一个任务怎么流转

在讨论串里给牵头的 Bot 发一条消息。它会用真正的 @ 把活交给其他 Bot，所有回复都回到同一个讨论串。

```text
你         → @ClaudeCode   任务 #42，已批准开工
ClaudeCode → @Grok         调研 #42 <问题>        （转发器核对议题，唤起 Grok 原生角色）
Grok 角色  → GitHub        在议题 #42 下评论
转发器     → @ClaudeCode   把结果发回同一个讨论串
ClaudeCode → @Codex        动手实现 / ClaudeCode → 你：汇总和需要你拍板的事
```

Bot 会在你写进角色说明的关卡处停下来等你。结果在三个地方：讨论串本身、GitHub 议题（Grok 的原文，同时存成 `/shared/<任务编号>/grok-<key>.md`）、`/shared/<任务编号>/`（文件）。详见 [SOP](docs/discord-sop.zh-CN.md)。

### 一次完整任务的时间线

一个真实的设计调研任务，交付物是一个离线能打开的 HTML 页面。Owner 只在示例规则的三个关卡说话，其余消息都是 Bot 之间互相交接。

| 时间 | 谁 → 谁 | 发生了什么 |
| --- | --- | --- |
| 0:00 | 你 → ClaudeCode | 带议题编号的任务，“已批准开工”（关卡 1） |
| 0:01 | ClaudeCode → Grok | 范围写进 `/shared/<任务编号>/scope.md`，发出调研问题 |
| 0:07 | Grok → ClaudeCode | 结果带 @ 回来；ClaudeCode 核对后改正了两处事实 |
| 0:08 | ClaudeCode → 你 | 可点击的小样和三个默认选项：继续、调整还是停（关卡 2） |
| — | 你 → ClaudeCode | “按默认继续” |
| 0:22 | ClaudeCode → Codex | 制作说明，逐字引用你的批准 |
| 0:39 · 0:49 | ClaudeCode ⇄ Codex | 两轮评审；Codex 在 `response-r1.md` / `response-r2.md` 里逐条回应 |
| 0:50 | Codex → 你 | 交付说明、页面、截图和检查结果都在 `/shared/<任务编号>/`（关卡 3） |

时间不含任务停在关卡 2 等你回复的那段。每一轮干活时，讨论串里都有一张进度卡显示已用时和 Bot 最近一步。同一个工作台里更早的一个任务也是这样跑完的，Owner 在关卡 3 收货后结项。

## 背后是哪个模型

| Discord 身份 | 背后的程序 | 模型 | 用谁的账号 |
| --- | --- | --- | --- |
| ClaudeCode | Claude Code，经 OpenAB 调用 | Claude Code 默认模型。最初搭建时记录到的是 `claude-opus-5-5` | 你的 Claude 订阅 |
| Codex | Codex CLI，经 OpenAB 调用 | Codex 默认模型。最初搭建时记录到的是 `gpt-6-astra` | 你的 ChatGPT 登录 |
| Grok | 一个转发脚本，**本身不调用任何模型** | 由 Grok App 里的原生角色决定 | 你的 Grok 账号 |

平时直接 @，不用每次选模型。默认模型会随供应商更新而变化；在意时请 Bot 报一下这次用的模型。想固定某个模型，在配置脚本里加 `--claude-model` 或 `--codex-model`（[说明](skills/octane-world/SKILL.md#models)）。

Discord 免费，不需要 Nitro。一个个人 Discord 账号就能管理服务器和三个应用；三个助手各用自己订阅的额度。

## 目前验证到哪一步

| 环节 | 状态 |
| --- | --- |
| ClaudeCode 与 Codex 在真实讨论串里互相 @ 并回复 | 已验证 |
| Codex 在容器里执行命令（`agent-full-access` 模式） | 已验证 |
| Codex 写进 `/shared` 的文件被 ClaudeCode 读出 | 已验证 |
| 三方读取公开网页 | 已验证 |
| Grok 状态回复，以及三个原生角色的 webhook 接收 | 已验证 |
| Grok 结果经真实 GitHub 议题自动回到讨论串 | 已验证，一个来回约 3 分钟 |
| 只对 ClaudeCode 说一句 → 它自动派给 Grok → 结果带 @ 回来 → ClaudeCode 自动向你汇总，全程无人转发 | 已验证 |
| 整个任务从开工、Grok 调研、Codex 制作、两轮评审到 Owner 收货，Owner 只在关卡说话 | 两个任务已验证 |
| 一次交接只发一条消息、只 @ 一次（`tool_display = "compact"`） | 已验证 |
| 讨论串里的实时进度卡，换到第二个频道也有 | 已验证 |
| 整套工作台换机备份与恢复 | 尚未演练 |

## 搭建自己的工作台

1. 准备一个允许你安装 Bot 的 Discord 服务器、一台装有 Docker Compose 和 Python 的主机，以及要用于 Claude Code 和 Codex 的账号。若要开通 Grok 路线，还需要已有的 Grok Bot 例程，以及允许该例程在议题下发表评论的 GitHub 仓库。
2. 在仓库根目录运行下面对应的一行，把 skill 安装给负责搭建的助手。在新会话里请它帮你搭建 ClaudeCode、Codex 和 Grok 共用的 Discord 频道。也可以直接按[搭建步骤](skills/octane-world/SKILL.md)操作。

   ```sh
   # Codex
   mkdir -p ~/.codex/skills && cp -R skills/octane-world ~/.codex/skills/
   # Claude Code
   mkdir -p ~/.claude/skills && cp -R skills/octane-world ~/.claude/skills/
   ```

3. 按提示在主机上输入三个 Bot 的 Token，校验身份，再分别登录 Claude Code 和 Codex 这两个供应商账号。Token 只在主机终端输入，不要贴进聊天。想确认某个 Bot 能否访问外部链接，可以请它打开一个公开网页，报出标题、实际用到的工具和模型。
4. 在频道里逐个 @ 测试。需要 Grok 自动回传时，按[例程与议题配置说明](skills/octane-world/references/grok.md)操作，用一个真实测试议题确认回复能回到发起请求的讨论串。派活格式是 `@Grok <角色> #123 问题`，角色词就是你在 `hooks` 里配置的名字；示例配置里 `前台`、`调研`、`反馈` 也能用，`状态` 等同于 `status`。

搭好之后，日常怎么开讨论串、怎么 @、怎么看交接和 Grok 回执、怎么收尾，见[Discord 使用 SOP](docs/discord-sop.zh-CN.md)。

想在任何频道、任何服务器里用，搭建时加 `--any-channel`：你把 Bot 邀请到哪里，它们就在哪里干活，仍然只认你和彼此，进度卡也跟着走。没加的话，每个新频道要把 ID 加进允许列表再重启（[SOP](docs/discord-sop.zh-CN.md#11-新开频道或服务器)）。

### 查看额度用量

可以选择让转发器在一个私密频道里放一组用量卡片，每个 Bot 一张：每项额度一条彩色进度条，写明还剩多少、什么时候重置，Codex 还会显示额外点数余额。每 15 分钟自动刷新，发 `@Grok 用量` 立即刷新。ClaudeCode 和 Codex 显示的是订阅额度，不是 API 花费；Grok 不提供用量数据，卡片上只统计转发次数。只需要配置一个频道 ID，见[步骤](skills/octane-world/SKILL.md#show-plan-usage-optional)（英文）。

### 看它们正在做什么

OpenAB 要等一轮做完才发回复，所以一轮干活超过 20 秒，转发器就会在讨论串里放一张实时进度卡：已用时、Bot 刚说的话、最近几步、同类活以往要多久。它读的是本机日志，不花额度，Bot 去哪个频道它就跟到哪个频道，见 [SOP](docs/discord-sop.zh-CN.md#10-看它们在干什么进度卡)。

### 交付文件自动打开

Bot 跑在容器里，碰不到你的桌面。它想让你看小样或交付时，会在回复最后写一行 `@Grok 打开 /shared/<任务编号>/<文件名>`。转发器跑在主机上，所以能直接用默认浏览器或应用打开文件，并回一个之后还能再点的本机链接。谁在关卡叫你，谁就发这一行；它忘了也没关系，只要回复 @ 了你又提到 `/shared` 里的网页，转发器也会自动打开。你只管看。想自己打开时，在任务讨论串里发 `@Grok 打开` 就行，见 [SOP](docs/discord-sop.zh-CN.md#5-文件放哪里)。

## 记录存在哪里

| 记录 | 存放位置 | 离开 Discord 后还在吗 |
| --- | --- | --- |
| 频道和讨论串里的消息 | Discord | 需要自己归档。个人数据包不含 Bot 的回复 |
| Worker 的登录、会话和工作区 | 主机上的 Docker 卷和运行目录 | 备份后就在 |
| ClaudeCode 与 Codex 互相交接的文件 | 运行目录里的 `shared` 文件夹 | 在 |
| Grok 的路由和交付状态 | 运行目录里的 SQLite | 在 |
| Grok 各角色的对话 | Grok Bot App | 留在 Grok |
| 交付物和决定 | GitHub 议题与项目仓库 | 在 |

查看日志、升级、备份和换机，见[运维说明](skills/octane-world/references/operations.md)（英文）。

## 保持私密

三个应用都关掉 **Public Bot** 和安装链接，别人就邀请不了；工作频道设成私密，并关掉 @everyone 创建邀请的权限。Bot 只接受 Owner 本人和彼此的任务与批准（[步骤](skills/octane-world/SKILL.md)，英文）。

### 和别人共用一个订阅

每个人建自己的三个 Discord 应用和自己的运行环境，在自己的主机上登录供应商账号，不要复制别人主机上的登录文件。这样两个工作台互不干扰，但共用同一份额度，用量面板显示的是两人的总和。请看清供应商条款：个人订阅通常只限一个人用。

## 凭据安全

Bot Token、登录码和 webhook 密钥只粘贴到主机的隐藏输入里。万一出现在聊天、议题或截图里，立刻重设：Developer Portal → Bot → **Reset Token**，再只替换那一个角色的文件（[步骤](skills/octane-world/references/operations.md#rotate-a-leaked-token)）。

## 许可证

[MIT](LICENSE)。各产品名称和图标归各自所有者。更新记录见 [CHANGELOG](CHANGELOG.md)。
