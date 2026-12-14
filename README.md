# Personal University · 个人大学

<p align="left">
  <a href="README.md"><strong>中文</strong></a> ·
  <a href="README.en.md">English</a>
</p>

<p align="left">
  <a href="https://github.com/zengzien060427-boop/personal-university/actions/workflows/test.yml">
    <img src="https://github.com/zengzien060427-boop/personal-university/actions/workflows/test.yml/badge.svg" alt="Test" />
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT License" />
  </a>
  <img src="https://img.shields.io/badge/Version-v0.4.0-informational.svg" alt="v0.4.0" />
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB.svg" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/MCP%20App-SEP--1865-6D28D9.svg" alt="MCP App SEP-1865" />
</p>

**把你常用的 AI 变成一个专属大学学习团队**——自动帮你盯着 Moodle 新讲义、校园邮件和作业截止日，用**聊天内交互式答题卡**一对一带你练真题，换新对话也不会忘记你学到哪里、老错在哪。

> 首批针对 **TUM（慕尼黑工业大学）** 与 **LMU（慕尼黑大学）** 场景打磨，其他高校学生同样适用。纯本地私有档案，开源免费（MIT）。

---

## 它能帮你解决什么？

- **告别信息到处散**：Moodle 课件更新、练习课改期、邮件通知、子日历截止日汇总成一份清晰简报，不再靠人肉每天刷十个页面。
- **换聊天不丢进度**：每门课自动维护学习停点、薄弱错因和下一步计划，下次打开新窗口直接接上，不用再从头自我介绍。
- **真正学会，而不是“看懂答案”**：导师先讲直觉、配图、用不同数据示范，再给你一道未见解的独立题——**交卷前绝不剧透答案**，交卷后逐小问批改并针对薄弱点自动出变式追练。
- **外语专业课友好**：支持**中文讲透 + 德语/原语言专业术语 + 原语言考试真题**组合，贴近真实考场。
- **默认极简隐私**：学习进度默认只记录「掌握状态、错因类型、待复习点和下一入口」，**默认不保存你的原始答卷和具体分数**；登录、选课、正式提交作业始终由你本人操作。

---

## 3 步快速开始

### 第 1 步：导入主 Skill
把仓库里的 [`skills/personal-university-bootstrap/`](skills/personal-university-bootstrap/SKILL.md) 整个文件夹导入你常用的 AI 工具（Antigravity、Codex、Claude Code、Gemini CLI，或在 ChatGPT / Claude / Gemini 网页端使用配套模板）。

### 第 2 步：发一句话启动搭建向导
在一个新的学生工作区里，直接发送这句话：

> 为我搭建个人大学，先看看这里能接什么，让我一次选好，然后带我跑通。

AI 会先静默检查你当前环境支持哪些接口，再让你一次勾选想接入的门户、邮箱、日历、教学方式和提醒频率，最后跑通体检。

### 第 3 步：直接开始学（可选加装原生答题卡）
搭好后直接开一节练习试试，比如：

> 用中文讲解 Kirchhoffsche Knotenregel，先演示，再用一道德语多问题让我独答。

如果你使用支持 **MCP Apps（SEP-1865）** 的客户端（例如 Antigravity），还可以加装仓库自带的 [`plugins/interactive-tutor/`](plugins/interactive-tutor/README.md) 插件，直接在聊天里弹出**多小问自由文本答题卡**——边填边看进度、支持部分交卷、点一下直接发回聊天批改。

---

## 团队里的 5 个角色

五个角色共用一份学生私有档案（公开配置使用中性标准键，你在私人空间或 Gem 里可以自由起喜欢的昵称）：

| 角色 | 干什么 |
|---|---|
| **导师 · `tutor`** | 讲解、配图示范、发独立题、逐小问批改、按错因安排追练或追赶进度 |
| **课务管家 · `registrar`** | 汇总校园邮件、多子日历与官方通知，区分作业/报名截止与本人完成状态 |
| **资料总指挥 · `coordinator`** | 巡检 Moodle 公告、讲义与习题版本变化，记录原件入口并合并简报 |
| **独立审查官 · `reviewer`** | 定期核查漏报、失效来源、逾期风险与未送达更新，防止系统静默失效 |
| **档案交接 · `handoff`** | 负责跨会话停点续接与角色换代核验，保持长期学习不断档 |

---

## 两种使用方式

| 层级 | 需要什么 | 适合谁 |
|---|---|---|
| [**跨宿主主 Skill**](skills/personal-university-bootstrap/SKILL.md) | 任意支持 Skill/指令的 AI；本地档案需 Python 3.10+（零第三方依赖，无需 npm） | **所有学生（推荐先从这里开始）**：一站搞定 5 角色、课务巡检、简报与跨会话教学 |
| [**可选交互答题卡插件**](plugins/interactive-tutor/README.md) | Node 20+ 构建；宿主需支持 MCP Apps 与聊天消息回传 | 希望在聊天窗口里直接用**原生多行主观题答题卡**作答并一键提交批改的学生 |

> 不支持原生答题卡的客户端会自动透明说明限制，**绝不会用 Markdown 横线、选择题或外部网页冒充原生答题卡**；仅在你主动选择普通聊天练习时才切换。

---

## 工作流程一览

```mermaid
flowchart TD
    Campus["已授权的 Moodle、邮箱与子日历"] --> Ops["课务管家与总指挥巡检"]
    Ops --> State["学生私有档案 · SQLite"]
    State --> Brief["按截止时间生成简报"]
    Brief --> Tutor["导师 · Agent / Web Chat / Gem"]
    Tutor --> Handoff["带修订号的交接与学习状态"]
    Handoff --> State
    State --> Review["审查官核验覆盖、送达与接续"]
```

<details>
<summary><strong>展开查看：五阶段一句话搭建向导流程图</strong></summary>

```mermaid
flowchart TD
    Start["一句话启动向导"] --> Detect["探测能力并选择接口"]
    Detect --> Smoke["按所选账号实读来源和简报"]
    Smoke --> Check{"doctor 体检"}
    Check -->|需补证或续登| Smoke
    Check -->|交互已就绪| Teach["导师开始教学"]
    Check -->|仅余调度待验| Trial["暂停注册并按授权首跑"]
    Trial -->|记录实际送达| Check
    Check -->|自主门禁通过| Loop["已验证任务按计划运行"]
    Loop -->|每周复核| Check
```

向导进度保存在学生的私有计划文件中，登录中断或换会话后可从断点继续。详情见 [五阶段向导](skills/personal-university-bootstrap/references/onboarding-wizard.md) 与 [脱敏计划示例](examples/onboarding_plan.example.json)。

</details>

---

## 进阶与开发者说明

以下内容面向想深入了解命令行、插件构建、定时任务、旧库升级与隐私边界的用户。

<details>
<summary><strong>1. 本地 CLI 演练与常用命令（Python 3.10+ 零依赖）</strong></summary>

在仓库根目录执行（如果系统命令是 `python3` 或 Windows 的 `py`，替换 `python` 即可）：

```sh
python skills/personal-university-bootstrap/scripts/campus.py demo ./demo-campus
python skills/personal-university-bootstrap/scripts/campus.py init ./student-workspace --school TUM --term 2026-WiSe --course "Circuits / Tutorial"
python skills/personal-university-bootstrap/scripts/campus.py doctor ./student-workspace --max-stale-hours 48
python skills/personal-university-bootstrap/scripts/campus.py deadline upsert ./student-workspace examples/deadlines.example.json
python skills/personal-university-bootstrap/scripts/campus.py deadline list ./student-workspace --active-only
python skills/personal-university-bootstrap/scripts/campus.py export-brief ./student-workspace --out ./student-workspace/shared-brief.md
```

- `demo` 会在独立目录用虚构资料跑完来源扫描、截止事项、简报导出与交接导入；真实简报可用 `--display-offset=+01:00` 指定展示偏移。
- 演练结束时 `doctor.ready_for_interactive_use` 为 `true`，`doctor.ready_for_autonomous_loop` 为 `false`（五个角色与定时任务首跑需在真实环境验证）。
- 需要覆盖已有角色与任务 Markdown 模板时，在同学校、同学期的 `init` 命令后追加 `--refresh-templates`（先备份个人改动）。

</details>

<details>
<summary><strong>2. 安装与构建可选交互答题卡插件（MCP App · Node 20+）</strong></summary>

```sh
cd plugins/interactive-tutor
npm install
npm run build
npm test
```

- 构建产物为单文件自包含 `app/answer-card.html` 与 `server/index.mjs`，默认严格 CSP（`default-src 'none'`），不加载外部 CDN。
- 配合主 Skill + SQLite 工作区使用时，插件默认只负责渲染答题卡（`render_answer_card`），由 `campus.py` 作为唯一主档案；无 SQLite 独立使用时可按 [插件说明](plugins/interactive-tutor/README.md) 显式开启 `--standalone-mastery`。
- 请在实际客户端中验证卡片可见、部分交卷可用且答卷能回传到原会话（`doctor` 不替代客户端 UI 验收）。

</details>

<details>
<summary><strong>3. 学习档案模式、定时任务与详细规范索引</strong></summary>

- **学习档案模式（[state.md](skills/personal-university-bootstrap/references/state.md)）**：默认使用 `mastery-only`，学生授权后仅保存知识点掌握状态、5 类错因、待复习点、下一入口和追击状态；需要本地保留原始答卷与分项评分时，显式使用 `--storage-mode full-private`。
- **定时任务（[scheduled-tasks.md](skills/personal-university-bootstrap/references/scheduled-tasks.md)）**：基础方案包含 `portal-check`、`mail-brief`、`weekly-review`；完整方案按需选用 `weekly-plan`、`daily-plan`、`portal-evening`、`handoff-check`。正常角色换代保持任务提示词不变（`diff = 0`），只原地更新路由指针。
- **更多参考文档与脱敏模板**：
  - [交互式教学规范](skills/personal-university-bootstrap/references/interactive-tutor.md) · [角色与追击规则](skills/personal-university-bootstrap/references/roles.md) · [搭建与核验](skills/personal-university-bootstrap/references/bootstrap.md)
  - [来源清单模板](examples/sources_manifest.example.json) · [导师 Gem 指令](examples/TUTOR_GEM_INSTRUCTIONS.example.md) · [课务管家 Gem 指令](examples/REGISTRAR_GEM_INSTRUCTIONS.example.md)

</details>

<details>
<summary><strong>4. 从旧版本（v0.1–v0.3.x）升级工作区</strong></summary>

先备份私有工作区目录，再用新版 CLI 显式迁移到 SQLite schema v4 并体检：

```sh
python skills/personal-university-bootstrap/scripts/campus.py status ./student-workspace
python skills/personal-university-bootstrap/scripts/campus.py doctor ./student-workspace
```

迁移会保留原有的已读时间、角色回执和历史学习证据，不会自动删除旧记录。详情见 [升级到 schema v4](skills/personal-university-bootstrap/references/state.md#升级到-schema-v4)。

</details>

<details>
<summary><strong>5. 宿主支持矩阵</strong></summary>

| 入口 | 搭建与本地命令 | 高频教学与规划 | 定时任务与真实连接 |
|---|---|---|---|
| Codex、Claude Code、Antigravity、Gemini CLI 等 Agent 宿主 | 自动探测 Skill、Shell 与读写权限；具备权限时运行 CLI | 可按角色教学；支持 MCP Apps 时可弹原生答题卡 | 按账户能力接入来源，原生定时任务需首跑实测验收 |
| ChatGPT 项目、Claude 项目 | 可配角色指令与资料；CLI 可由本地 Agent 配合运行 | 适合用共享简报和交接块跨会话学习 | 需核对任务执行环境对来源与档案的读写权限 |
| Gemini Gem / 其他 Web Chat | 复制角色指令，上传或挂载私有简报 | 适合混合模式日常教学与规划 | 需分别验收新版简报读取与交接回写 |

参考文档：[Agent Skills 规范](https://agentskills.io/specification) · [Gemini CLI Skills](https://geminicli.com/docs/cli/skills/) · [ChatGPT 定时任务](https://help.openai.com/en/articles/10291617-scheduled-tasks-in-chatgpt) · [Claude Cowork 定时任务](https://support.claude.com/en/articles/13854387-schedule-recurring-tasks-in-claude-cowork) · [Gemini 定时任务](https://support.google.com/gemini/answer/17094710)

</details>

---

## 隐私边界与安全说明

- 学生数据保存在**仓库外的私有工作区**，示例目录由 `.gitignore` 排除；公开仓库只存放脱敏示例。
- 学校密码、2FA、含密钥的 `.ics` 订阅地址与浏览器登录态留在本地受权 profile 或系统凭据管理中，绝不写入公开仓库。
- 校园选课、报考、正式作业提交与外发邮件**始终由学生本人操作或明确授权**。

## 测试与开源许可

```sh
python -m unittest discover -s tests -v
```

GitHub Actions 持续验证 **Linux / macOS / Windows × Python 3.10–3.14 & Node 20 / 22 / 24**。开源协议见 [MIT License](LICENSE)，完整版本记录见 [CHANGELOG](CHANGELOG.md)。TUM 与 LMU 校名仅用于说明首批适配范围，本项目由社区维护。
