# Personal University · 个人大学

把个人教务和学习团队搭到自己常用的 AI 里。首批面向 TUM 和 LMU。五个角色共用一份学生私有档案。课务管家处理邮件和课务，总指挥核对 Moodle 与资料版本，导师负责教学和独答评估，审查官核验，交接工作流保持学习接续。

**v0.4.0** 使用 Python 3.10+ 标准库和 SQLite schema v4。学生在常用 AI 里发一句话，Agent 就会探测本次会话能调用的接口，给出一份可多选的接入菜单。学生完成必要的登录和授权后，Agent 逐项实测并用 `doctor` 检查还有哪些环节需要处理。

公开代码与标准配置使用中性职能键 `tutor`（导师）、`registrar`（课务管家）、`coordinator`（资料总指挥）、`reviewer`（独立审查官）和 `handoff`（档案交接）。学生可以在私人工作区、Web Chat 或 Gem 里自由设置展示昵称，配置和回执继续使用标准键。

## 先选使用方式

| 层级 | 需要什么 | 学生能做什么 |
|---|---|---|
| [跨宿主主 Skill](skills/personal-university-bootstrap/SKILL.md) | 支持指令的 Agent。使用本地档案时需要 Python 3.10+，无需 npm | 建立五个角色，接入课务，按模块学习、独答、批改和接续 |
| [可选 SEP-1865 MCP App](plugins/interactive-tutor/README.md) | 构建用 Node 20+，宿主需支持 MCP Apps 和向当前对话回传消息 | 在聊天内逐小问多行作答，查看填写进度，部分交卷，继续变式练习 |

先用主 Skill 运行。需要答题卡时，在插件目录运行 `npm install`、`npm run build`、`npm test`，按插件说明注册服务。普通 MCP 连通只证明工具可调用。还需在实际客户端确认卡片可见、部分交卷成功且答案回到原会话。

[学习档案模式](skills/personal-university-bootstrap/references/state.md) 默认推荐 `mastery-only`。学生授权后仅保存学习状态。另行明确授权才使用 `--storage-mode full-private` 保存答卷和具体评分。有 SQLite 时插件只渲染，独立 JSON 仅供没有 SQLite 的教学场景。宿主自己的聊天记录保留设置另行管理。

## 交互式导师

试说「用中文讲解 Kirchhoffsche Knotenregel，先演示，再用一道德语多问题让我独答」。[交互式教学规范](skills/personal-university-bootstrap/references/interactive-tutor.md) 已内嵌到新生成的导师模板。支持原生答题卡的客户端可分问填写、部分交卷。缺少能力时导师会说明限制，只有学生选择普通聊天练习才切换。doctor 不验证原生组件。

批改后按错因选择变式、重讲或补先修。学习状态写入须获授权，默认不归档原答和具体分数。旧工作区请备份后合并新版导师和任务规则，或在原 init 命令追加 `--refresh-templates` 覆盖全部角色和任务模板。既有 Gem 需更新指令。

导师默认按完整能力模块教学。需要追赶时，学生可以要求开启追击，一起对齐课堂和独答进度，减少重复练习，逐科追平后回到正常节奏。原有学生空间的角色配置由学生自定义，已有工作区可将新版 [导师教学规则](skills/personal-university-bootstrap/references/roles.md) 合入现有角色，已建立的 Gem 则在指令中合入相应章节。

## 架构

```mermaid
flowchart TD
    Campus["已授权的 Moodle、邮箱与子日历"] --> Ops["课务管家与总指挥巡检"]
    Ops --> State["学生私有档案 · SQLite"]
    State --> Brief["按截止时间生成简报"]
    Brief --> Tutor["导师 · Web Chat 或 Gem"]
    Tutor --> Handoff["带修订号的交接与独答证据"]
    Handoff --> State
    State --> Review["审查官核验覆盖、送达与接续"]
```

## 快速开始

把 `skills/personal-university-bootstrap/` 整个目录导入支持 Skill 的宿主。在新的学生工作区发送一句话即可启动：

> 为我搭建个人大学，先看看这里能接什么，让我一次选好，然后带我跑通。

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

选择结果和下次要做的动作保存在学生的私有计划中。换会话后从断点继续。网页教学端可使用授权搭档返回的体检结果；没有执行端时保留手动教学。见[五阶段向导](skills/personal-university-bootstrap/references/onboarding-wizard.md)和[脱敏计划示例](examples/onboarding_plan.example.json)。

在仓库根目录执行。如果系统的命令是 `python3` 或 Windows 的 `py`，用对应命令替换 `python`。

```sh
python skills/personal-university-bootstrap/scripts/campus.py demo ./demo-campus
python skills/personal-university-bootstrap/scripts/campus.py init ./student-workspace --school TUM --term 2026-WiSe --course "Circuits / Tutorial"
python skills/personal-university-bootstrap/scripts/campus.py doctor ./student-workspace --max-stale-hours 48
python skills/personal-university-bootstrap/scripts/campus.py deadline upsert ./student-workspace examples/deadlines.example.json
python skills/personal-university-bootstrap/scripts/campus.py deadline list ./student-workspace --active-only
python skills/personal-university-bootstrap/scripts/campus.py export-brief ./student-workspace --out ./student-workspace/shared-brief.md
```

`demo` 在独立目录用虚构资料演练全局来源、截止事项、简报和交接导入。真实简报可用 `--display-offset=+01:00` 指定展示偏移；其接续指针和变更 ID 可供导师跨会话恢复。旧档案可直接用新 CLI 的 `status DIR` 打开并迁移，可先备份私有目录。

演练结束时 `doctor.ready_for_interactive_use` 为 true，`doctor.ready_for_autonomous_loop` 为 false。查看 `blockers` 可见五个角色和真实首跑回执尚待验证。已有空间升级时可按上例重跑同学校、同学期的 `init`；需要替换自定义角色及任务 Markdown 时才追加 `--refresh-templates`。

### 定时任务

基础方案包括资料晨检、课务晨报与独立审查。完整方案可选日规划、周规划、课堂晚检及长度接续巡检，独立审查可按日执行并在周末同轮复盘。七份任务模板由 `init` 生成，选择及注册由宿主按授权完成。[定时任务提示词](skills/personal-university-bootstrap/references/scheduled-tasks.md) 包含动态接续、晨晚去重、日周交接和独立审查的规则。已有用户可显式刷新模板，由 Agent 对照原任务配置定点合入变更并回读；日常导师换代只更新统一入口。

Agent 按 [搭建与核验](skills/personal-university-bootstrap/references/bootstrap.md) 补齐角色、来源、调度和回执。用 [来源清单模板](examples/sources_manifest.example.json) 配置日历和课程。网页端可复制 [导师指令](examples/TUTOR_GEM_INSTRUCTIONS.example.md) 和 [课务管家指令](examples/REGISTRAR_GEM_INSTRUCTIONS.example.md)，按宿主支持上传简报。`import-handoff` 的格式见 [档案与配置](skills/personal-university-bootstrap/references/state.md)。

## 升级旧工作区

v0.1–v0.3.0 的私有工作区先备份目录，再用新版 CLI 显式迁移并检查结果。

```sh
python skills/personal-university-bootstrap/scripts/campus.py status ./student-workspace
python skills/personal-university-bootstrap/scripts/campus.py doctor ./student-workspace
```

迁移会保留已读时间、角色回执和学习证据。若同时存在旧键和新键，保留两份回执，运行时以新键为准。私有模板继续从已有路径读取。详情见[升级到 schema v4](skills/personal-university-bootstrap/references/state.md#升级到-schema-v4)。

## 宿主支持矩阵

| 入口 | 搭建与本地命令 | 高频教学和规划 | 定时及真实连接 |
|---|---|---|---|
| Codex、Claude Code、Antigravity、Gemini CLI 等 Agent 宿主 | 由当前会话探测 Skill 入口、Shell 和读写权限；具备权限时可运行 CLI | 可按角色配置教学 | 按账户能力连接来源，原生任务或获授权的运行器须单独验证 |
| ChatGPT 项目、Claude 项目 | 可配置指令和资料，CLI 由具备本地工具的 Agent 运行 | 可用共享简报和交接模板 | 核对任务执行环境能否读取来源和写入共享档案 |
| Gemini Gem / 其他 Web Chat | 复制角色指令，提供简报文件或私有资料入口 | 适合混合模式中的日常教学和规划 | 由获授权的 Agent 按实际能力注册任务。新版简报读取和交接回写分别验收 |

真实 Moodle、子日历、邮箱、任务和收件账号须分开实测。拿到实际任务与收件证据后，才报告后台可靠运行。[Agent Skills 格式](https://agentskills.io/specification) · [Gemini CLI Skills](https://geminicli.com/docs/cli/skills/) · [ChatGPT 定时任务](https://help.openai.com/en/articles/10291617-scheduled-tasks-in-chatgpt) · [Claude Cowork 定时任务](https://support.claude.com/en/articles/13854387-schedule-recurring-tasks-in-claude-cowork) · [Gemini 定时任务](https://support.google.com/gemini/answer/17094710)

## 隐私边界

学生数据保存在仓库外的私有工作区，快速示例目录由 `.gitignore` 排除。学校密码、2FA、带密钥的订阅地址和浏览器会话留在获授权的本地 profile 或凭据系统。公开仓库只存脱敏示例。简报含必要的课务、出处与核验时间，避开原答和评分。同步到 Google Docs、Notion 或聊天工具前确认收件账号及权限，并审查正文和链接。`.gitignore` 只对未跟踪文件生效，发布前检查已跟踪文件和历史。校园报考、正式提交与邮件外发由用户明确授权处理。

## 测试与许可

```sh
python -m unittest discover -s tests -v
```

GitHub Actions 配置覆盖 Linux、macOS、Windows 和 Python 3.10–3.14 和 Node 20、22、24。开源许可见 [MIT](LICENSE)，版本记录见 [CHANGELOG](CHANGELOG.md)。TUM 与 LMU 校名用于说明适用范围，本项目由社区维护。
