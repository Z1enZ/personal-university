# Personal University · 个人大学

带一份讲义来，让 AI 用中文讲懂概念，再用德语出题，下一次接着学。

**中文** / [English](README.en.md) · [**下载 v0.4.0 测试包**](https://github.com/zengzien060427-boop/personal-university/releases/download/v0.4.0/personal-university-v0.4.0.zip) · [**快速开始**](#快速开始) · [**反馈问题**](https://github.com/zengzien060427-boop/personal-university/issues)

[![Test](https://github.com/zengzien060427-boop/personal-university/actions/workflows/test.yml/badge.svg)](https://github.com/zengzien060427-boop/personal-university/actions/workflows/test.yml) · MIT 开源协议 · 当前发布包：`v0.4.0`（与 `main` 开发文档可能有小幅差异）

![Personal University 交互式答题卡演示（模拟宿主预览）：左侧为虚构电路课程 EE-01 德语双问题干与电路示意图，右侧为填写公式实时预览与仅交 a 问的部分提交状态](docs/assets/answer-card-demo.png)

> 上图为**模拟宿主预览**（虚构电路示例 `EE-01`，不含任何真实学生数据或个人账号）。实际聊天内交互式答题卡需要宿主支持 MCP Apps 与消息回传；开发中新增的逐问批改卡属于预览特性，暂未包含在 `v0.4.0` 发布包中。

---

## 为什么做这个项目？

- **先学起来，再决定要不要接教务**：你可以只带一份本地讲义 PDF 开始学习；等你愿意时，再按需接入你本人授权的 Moodle、校园邮件或子日历。
- **真正独答，而不是“看懂答案”**：导师先用中文讲清直觉与推导、换数据完整示范，再给一道未见解的原语言题目——交卷前隐藏答案，交卷后逐小问批改并按错因安排变式追练。
- **跨会话接续进度**：仅在你明确授权后才保存学习状态（默认只记掌握状态、错因类型、待复习点与下一入口，不保存原始答卷和具体分数）；新会话读回原有私有档案即可接着学，云端同步由你本人选择是否开启。
- **首批面向 TUM 与 LMU，其他高校同样适用**：支持「母语讲解 + 原语言专业术语 + 原语言考试题目」，德文版文档可作为后续社区扩展。

---

## 快速开始

**建议先用你手头的一份本地讲义试学 10 分钟**——校园登录、邮箱、日历和定时任务以后再按需启用。

### 路线 A · Agent 用户（Antigravity、Codex、Claude Code、Gemini CLI）
1. 下载并解压 [`personal-university-v0.4.0.zip`](https://github.com/zengzien060427-boop/personal-university/releases/download/v0.4.0/personal-university-v0.4.0.zip)（当前公开测试版）。
2. 把解压后的整个 [`skills/personal-university-bootstrap/`](skills/personal-university-bootstrap/) 文件夹导入你的 Agent 宿主。
3. 在新的私有学习目录里附上你的讲义，发送下面的启动语即可开始。

### 路线 B · 网页聊天用户（ChatGPT、Claude、Gemini）
1. 打开 [`examples/TUTOR_GEM_INSTRUCTIONS.example.md`](examples/TUTOR_GEM_INSTRUCTIONS.example.md)，复制里面的导师指令粘贴到你的项目指令或 Gem 中。
2. 附上你自己的讲义 PDF 或笔记，发送下面的启动语即可试学。
3. 说明：普通网页聊天环境**无法保证后台自动巡检**课程门户或邮件，若需要自动巡检请搭配路线 A 的 Agent 宿主。

### 可直接复制的首次启动语

```text
请用我提供的一份讲义教一个知识点。先讲再演示，随后给我一道独答题。先不接邮箱、日历或定时任务，保存前先问我。
```

> 若后续想开启完整的五阶段校园接入（Moodle、邮箱、子日历与定时巡检），再发送：「为我搭建个人大学，先看看这里能接什么，让我一次选好，然后带我跑通。」

### 新手常见 3 问
- **需要额外付费吗？** 本项目采用 MIT 协议开源免费，无需额外服务器或订阅费，直接使用你手头已有的 AI 工具即可。
- **会不会泄露学校账号？** 学校登录、2FA、选课与作业提交始终由你本人完成，密码与私有订阅链接留在你本地受权环境，绝不上传公开仓库。
- **我手头的 AI 能不能用？** 主流统一工作台（Antigravity、Chat+Work 合并版 ChatGPT、Chat+Cowork 合并版 Claude、Codex、Claude Code）推荐单入口直接闭环；纯网页聊天或独立额度池搭档（如 Gemini 网页）也可先按路线 B 试学。

---

## 两种使用层级

| 层级 | 需要什么 | 你能获得什么 |
|---|---|---|
| [**跨宿主主 Skill**](skills/personal-university-bootstrap/) | 支持 Skill 或指令的 AI；本地私有档案需 Python 3.10+（仅标准库，无需 npm） | 五个协作角色、模块化教学与错题追练、经授权后的学习状态接续，以及可选课务巡检 |
| [**可选交互答题卡插件**](plugins/interactive-tutor/README.md) | Node 20+ 构建；宿主需支持 MCP Apps（SEP-1865）与向当前会话回传消息 | 聊天内原生多小问自由文本答题卡、填写进度提示与部分提交回传批改 |

> 当客户端不支持原生答题卡或消息回传时，导师会如实说明能力限制，**不会用 Markdown 空白横线、选择题、Flashcards 或外部网页冒充原生答题卡**；仅当你主动选择普通聊天练习时才切换。

---

## 团队里的 5 个角色

五个角色共用经你授权维护的私有档案（公开配置使用中性标准键，在私人空间或 Gem 里可自由起昵称）：

| 角色 | 职责 |
|---|---|
| **导师 · `tutor`** | 讲解概念、示例演示、发独立题、逐小问批改、按错因追练或按证据追赶进度 |
| **课务管家 · `registrar`** | 在授权范围内汇总校园邮件、子日历与官方通知，区分截止日与本人完成状态 |
| **资料总指挥 · `coordinator`** | 按授权巡检 Moodle 公告、讲义与习题版本变化，登记原件入口并合并简报 |
| **独立审查官 · `reviewer`** | 核查漏报、失效来源、逾期风险与未送达更新 |
| **档案交接 · `handoff`** | 负责跨会话停点核验与角色换代接续，正常换代保持定时任务提示词不变 |

---

## 工作流程一览

```mermaid
flowchart TD
    Campus["经授权的 Moodle、邮箱与子日历（可选）"] --> Ops["课务管家与总指挥巡检"]
    Ops --> State["学生私有档案 · SQLite"]
    State --> Brief["按截止时间生成简报"]
    Brief --> Tutor["导师 · Agent / Web Chat / Gem"]
    Tutor --> Handoff["授权后更新学习状态与接续指针"]
    Handoff --> State
    State --> Review["审查官核验覆盖、送达与接续"]
```

<details>
<summary><strong>展开查看：五阶段校园接入向导流程图</strong></summary>

```mermaid
flowchart TD
    Start["启动校园接入向导"] --> Detect["探测能力并选择接口"]
    Detect --> Smoke["按所选账号实读来源和简报"]
    Smoke --> Check{"doctor 体检"}
    Check -->|需补证或续登| Smoke
    Check -->|交互已就绪| Teach["导师开始教学"]
    Check -->|仅余调度待验| Trial["暂停注册并按授权首跑"]
    Trial -->|记录实际送达| Check
    Check -->|自主门禁通过| Loop["已验证任务按计划运行"]
    Loop -->|每周复核| Check
```

向导进度保存在私有计划中，登录中断或换会话读回原计划后可从断点继续。见 [五阶段向导](skills/personal-university-bootstrap/references/onboarding-wizard.md) 与 [脱敏计划示例](examples/onboarding_plan.example.json)。

</details>

---

## 进阶与开发者说明

<details>
<summary><strong>1. 本地 CLI 演练与常用命令（Python 3.10+ 标准库）</strong></summary>

在仓库根目录执行（如系统命令为 `python3` 或 Windows 的 `py`，替换 `python` 即可）：

```sh
python skills/personal-university-bootstrap/scripts/campus.py demo ./demo-campus
python skills/personal-university-bootstrap/scripts/campus.py init ./student-workspace --school TUM --term 2026-WiSe --course "Circuits / Tutorial"
python skills/personal-university-bootstrap/scripts/campus.py doctor ./student-workspace --max-stale-hours 48
python skills/personal-university-bootstrap/scripts/campus.py deadline upsert ./student-workspace examples/deadlines.example.json
python skills/personal-university-bootstrap/scripts/campus.py deadline list ./student-workspace --active-only
python skills/personal-university-bootstrap/scripts/campus.py export-brief ./student-workspace --out ./student-workspace/shared-brief.md
```

- `demo` 仅在独立目录使用虚构资料演练，不连接真实学校。真实简报可用 `--display-offset=+01:00` 指定固定展示偏移。
- 需替换已有角色和任务 Markdown 模板时，在同学校、同学期的 `init` 后追加 `--refresh-templates`（请先备份个人修改）。

</details>

<details>
<summary><strong>2. 构建与测试可选交互答题卡插件（MCP App · Node 20+）</strong></summary>

```sh
cd plugins/interactive-tutor
npm ci
npm run build
npm test
```

- 使用官方 `@modelcontextprotocol/ext-apps` 与 `esbuild` 打包为单文件自包含 `app/answer-card.html` 与 `server/index.mjs`，严格遵循 `default-src 'none'` CSP，不加载外部 CDN。
- 配合 SQLite 主档案使用时，插件默认只渲染答题卡；无 SQLite 独立使用时按 [插件说明](plugins/interactive-tutor/README.md) 显式启用 `--standalone-mastery`。
- 请在实际客户端单独验证卡片展示、部分交卷与答卷回传（`doctor` 与模拟测试不能替代真实客户端验收）。

</details>

<details>
<summary><strong>3. 学习状态模式、定时任务与详细规范索引</strong></summary>

- **学习档案模式（[state.md](skills/personal-university-bootstrap/references/state.md)）**：默认采用 `mastery-only`，仅在授权后保存知识点掌握状态、5 类错因、待复习点、下一入口和追击状态；仅当学生明确选择 `--storage-mode full-private` 时才保存私有原答与分项记录。
- **定时任务（[scheduled-tasks.md](skills/personal-university-bootstrap/references/scheduled-tasks.md)）**：基础 3 项（`portal-check`、`mail-brief`、`weekly-review`）+ 可选 4 项（`weekly-plan`、`daily-plan`、`portal-evening`、`handoff-check`）。正常角色换代保持任务提示词不变（`diff = 0`）。
- **参考规范与脱敏示例**：[交互式教学规范](skills/personal-university-bootstrap/references/interactive-tutor.md) · [角色与追击规则](skills/personal-university-bootstrap/references/roles.md) · [搭建与核验](skills/personal-university-bootstrap/references/bootstrap.md) · [来源清单模板](examples/sources_manifest.example.json) · [导师指令模板](examples/TUTOR_GEM_INSTRUCTIONS.example.md) · [课务管家指令模板](examples/REGISTRAR_GEM_INSTRUCTIONS.example.md)。

</details>

<details>
<summary><strong>4. 从旧版本（v0.1–v0.3.x）升级工作区</strong></summary>

先备份私有工作区目录，再用新版 CLI 显式迁移到 SQLite schema v4 并体检：

```sh
python skills/personal-university-bootstrap/scripts/campus.py status ./student-workspace
python skills/personal-university-bootstrap/scripts/campus.py doctor ./student-workspace
```

迁移会保留原有已读时间、角色回执与历史私有学习证据，不会自动删除旧数据。详情见 [升级到 schema v4](skills/personal-university-bootstrap/references/state.md#升级到-schema-v4)。

</details>

<details>
<summary><strong>5. 宿主支持矩阵</strong></summary>

| 入口类型 | 搭建与本地命令 | 高频教学与规划 | 定时任务与真实连接 |
|---|---|---|---|
| **统一工作台宿主**（Antigravity、新版 Chat+Work ChatGPT、新版 Chat+Cowork Claude、Codex、Claude Code） | 自动探测当前会话的 Skill、Shell 与读写权限；具备权限时直接运行 CLI | **默认推荐单入口闭环**；支持 MCP Apps 且已验证回传时可用原生答题卡 | 按账户权限连接来源，定时任务须经本人授权并完成首跑实测 |
| **纯网页聊天 / 独立额度池搭档**（无工具网页会话、Gemini Gem 等） | 无需本地安装；如需自动化巡检可另配本地 Agent 端 | 复制角色指令并附讲义或简报试学，适合省额度双端分流 | 普通纯聊天无法保证后台自动巡检；简报读取与交接回写需分别验收 |

参考：[Agent Skills 规范](https://agentskills.io/specification) · [Gemini CLI Skills](https://geminicli.com/docs/cli/skills/) · [ChatGPT 定时任务](https://help.openai.com/en/articles/10291617-scheduled-tasks-in-chatgpt) · [Claude Cowork 定时任务](https://support.claude.com/en/articles/13854387-schedule-recurring-tasks-in-claude-cowork) · [Gemini 定时任务](https://support.google.com/gemini/answer/17094710)

</details>

---

## 隐私边界与安全说明

- 学生私有数据保存在仓库外的私有目录，本公开仓库仅保留脱敏示例；云端同步由学生本人显式选择并确认收件账号。
- 学校密码、2FA、带密钥的 `.ics` 订阅链接与浏览器登录态留在本地受权 profile 或系统凭据管理中，绝不写入公开仓库。
- 校园选课、报考、正式作业提交与邮件外发始终由学生本人操作或明确授权。

## 测试与许可

```sh
python -m unittest discover -s tests -v
```

GitHub Actions 持续验证 **Linux / macOS / Windows × Python 3.10–3.14 & Node 20 / 22 / 24**。开源协议见 [MIT](LICENSE)，版本记录见 [CHANGELOG](CHANGELOG.md)。TUM 与 LMU 校名仅用于说明首批适配范围，本项目由社区维护。
