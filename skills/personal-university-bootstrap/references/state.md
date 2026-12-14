# 档案与配置

学习档案写入须有授权。无授权只在当前对话教学。授权后默认仅用最小交接，禁止把原答或分数塞入自由文本。旧档保留。仅另行明确授权完整留档才调用 `record`，私有 `resume` 可能含历史原答，勿整段分享。

## 选择一个学习主档案

未授权仅在当前会话教学。授权后分别确定记录范围和唯一写入方。

| 模式 | 本地 SQLite 工作区 | 独立 MCP App |
|---|---|---|
| `mastery-only`（默认） | 只用 import-handoff 和 resume，拒绝 record | 仅显式启用独立存储时读写 mastery_state.json |
| `full-private`（另行明确授权） | 允许 record 写入原答和分项，简报仍须脱敏 | 不支持，选 SQLite 并保持插件只渲染 |

本地建档用 `init DIR --school TUM --term TERM --course COURSE --storage-mode mastery-only`。以原学期和课程重新运行并显式指定模式可切换，省略参数保留已选模式。用 status 或 doctor 核对 profile.storage_mode。切回最小模式隐藏历史 attempt，不删除证据。尚未设置模式的旧库限制新增写入，私有 resume 保留历史答卷读取兼容性。旧库先备份再迁移，切换前将下一题单独作脱敏交接。

SQLite 模式以 campus.sqlite3 为准，插件默认只渲染。仅无 SQLite 的独立课堂可在授权后用 `--standalone-mastery --data-dir=绝对私有目录`。同目录冲突须停写并核对，禁止自动合并或双写。跨目录无法自动判定学生身份，换主档前停用旧写入，核对课程、模块和最新停点，手动转写最小字段后回读。

两端统一五类错因 concept、formula、calculation、unit、expression。旧 JSON 的 conceptual 读作 concept。JSON mastered 对应 SQLite verified，须有独答证据。in_progress 未独验按 unverified，partial 保持 partial。blocked 表示先修阻塞，复核后可用 follow_up=prerequisite，不能直接当作课堂追赶。队列、下一入口分别对应 review、next_question。自由文本只写简短知识点和题目入口，禁止夹带原答或得分，写入方须按上下文核对。工具无法识别所有改写后的敏感内容。

在学生拥有并且定时运行器、导师和接手入口都能读到的私有位置维护一个主档案。网页宿主可用私有页面、连接器或持久项目文档实现下列结构。脚本提供本地 SQLite 实现和离线演练。以部署时选定的一个实现为主，复用同一位置。

| 区域 | 保存什么 |
|---|---|
| 学生空间 | 学校、学期、课程、时区、唯一档案入口、当前修订号、角色入口和写权限 |
| 来源与版本 | 每课的来源类型、访问状态、最后成功检查时间、可验证范围、原始链接及文件内容标识。授权失效时保留最后成功记录 |
| 截止事项 | `id, course, type, title, opens_at, due_at, url, source, student_status`。原文时间与学生本人完成状态分别记录 |
| 已验证更新 | 课程、资源 ID、旧/新版本、原始链接、发现时刻、写入状态及导师读取时间。使用稳定证据 ID 对重试去重 |
| 学习证据（仅完整留档） | 题目 ID、题设、原答/原图、首次或复测、分项与教师订正，保留历史证据 |
| 学习停点 | 按课程保存当前目标、准确下一题或可取原件入口、未验收内容、修订号与对应原证据，以及可选的学习节奏、课堂停点和延期缺口 |
| 自动化 | 稳定用途、实际任务 ID、时区、时间表、覆盖范围、提醒目的地、最近成功/失败及下次运行、验证证据 |
| 交接与审查 | 接手入口、精确停点、当前修订号、第一步、已读核验和待修事项 |

写入顺序：保留原证据并读回，再更改派生状态。写前重读最新修订，对同一领域的新事件合并。分别确认资料已检查、结果已写入、导师已读取。只有实际读回才记录已读。遇到失败或重复启动时复用原事件和任务 ID。

本地命令以 `python <skill-directory>/scripts/campus.py` 开头。

- `init DIR --school TUM --term 2026-WiSe --course "课程名称"` 创建或复用档案，重复 `--course` 增加课程，锁定学校和学期。任务清单保存为 `planned`，随后由宿主创建和验证任务。
- `scan DIR SNAPSHOT.json` 由实际采集者提供 `{source, course, checked_at, status, items}`。`status` 可为 `ok` 或 `unavailable`。成功时每条 `items` 提供 `{id, title, url, version}`，其中 `version` 由已取得的内容哈希或已验证的源版本构成。扫描本地文件时把 `url` 设为 `null`，标题用可分享的资料名。输入只包含该次实际核到的条目，缺席的条目不自动判定为已删除。失效不修改最后成功的文件基线。
- `status DIR` 读取当前来源状态、共享事件、角色和计划任务。`ack DIR EVENT_ID` 在导师确认读到该事件后标记已读。
- `bind DIR RECEIPT.json` 把实际宿主结果写入档案。基础字段为 `{kind, name, status}`。角色用 `kind: role`，由 `configured` 到 `verified`，提供 `entry`、`mode`，核验时附 `evidence`。任务用 `kind: job`，由 `registered-unverified` 到 `verified`，提供 `external_id`、`schedule`、`timezone`，核验时附 `evidence`，并按实际可取结果补充分发目的地、最新运行和下一次运行。任何 `blocked` 状态提供 `reason`。试跑材料不能证明真实任务运行；只在实际调用后写真实回执。
- `record DIR ATTEMPT.json` 保存 `{id, course, question, answer, parts, next_question}`。每个 `parts` 项含 `{label, score, max}`，未作答时 `answer` 为 `null`、`parts` 为空。重复提交同一 ID 仅接受完全一致的内容。`resume DIR --course "课程名称"` 按模式读回可用证据及下一题。

初始化默认保留已有的角色及任务 Markdown，并补齐缺少的标准模板。显式执行 `init DIR --school TUM --term TERM --course COURSE --refresh-templates` 会替换五个角色和七个任务的提示词模板。保留过的个人模板改动可先备份。刷新后在宿主实际入口核对使用的版本，按授权差异更新已有任务并回读配置。学校、学期须匹配已有工作区，模板生成及刷新均只写本地文件。

任务每轮读取唯一主档案（SQLite 的 `status` 或等价当前状态）中导师实际 `entry`、角色状态及当前交接接手结果。执行任务的宿主入口另行维护。遵循三分离落盘边界：任务提示词模板保持冻结且不硬编码具体聊天 ID/URL/代次名；当前路由指针仅原地覆写（SQLite `bindings` 或等价路由指针文件）；换代源与接手流水只追加写入历史记录（独立的 `handoff_history.md`），不得回写进任务提示词或路由指针。私有计划保存实际选择的任务用途、当前规则、周路线、授权目标和调度，常规接续只更新导师路由。 只有对照前后完整提示词才可确认零变更，缺少读回证据须报告未核。

## 就绪度与接入断点

运行 `doctor DIR [--max-stale-hours 48]` 获取一次 JSON 快照。临时目录需要容纳一份数据库和现有 WAL；只用文件读取访问学生原库，在私有临时副本上用 SQLite 查询，退出时清理副本。复制期间数据变化、存在活跃回滚日志或文件不可读时返回阻塞，等写入结束重试。没有档案时不会创建。旧版 schema 返回版本及迁移建议，两门禁关闭，其余未知数值为 null；备份后显式运行 `status DIR` 才迁移。较新 schema 使用匹配的 CLI。

| JSON 字段 | 解释 |
|---|---|
| profile、courses_count、schema_version | 仅展示脱敏的学校、学期、时区及课程数和 SQLite 版本号 |
| roles / jobs | statuses 按固定角色或七个任务用途给出状态。unverified_roles / unverified_jobs 分别列出各自缺少验证的用途；可选未启用任务保持 planned，status 中以 optional 标明其属于扩展用途 |
| sources | 每个来源与课程（或 __global__）组合计一条。total、ok、unavailable_sources；stale_sources 按最后成功时刻计算，含从未成功项，阈值为非负整数小时 |
| updates / deadlines | 变更总数及导师未读数。active_count 含未完成且未过期项和未定截止，urgent_72h_count 含恰好到期和恰好 72 小时，unknown_status_count 统计全部历史及当前状态未知项 |
| ready_for_interactive_use | 至少一门课、一个 ok 来源，且导师为 configured 或 verified |
| ready_for_autonomous_loop | 至少一门课、五角色全部 verified、至少一个 ok 来源、没有 unavailable、至少一项任务 verified |
| blockers | 每项包含稳定的 code 和可执行的 action，按需附角色或脱敏来源。无法检查时门禁关闭。命令成功输出报告时退出码为 0，自动化读取布尔字段 |

陈旧和未读供审查官跟进，均不独立改变上述门禁。doctor 汇总已登记的回执；向导还要逐项核对所选但尚未登记的来源、消费者回读及该任务自己的首跑。私有接入计划保留六槽位、多账号标签、tier、每分支证据、阶段和下一步。发布仓库仅含脱敏示例。

## 升级到 schema v4

对 v0.1–v0.3.0 的工作区，先备份私有目录，再显式运行 `status DIR` 迁移。迁移前 `doctor DIR` 返回 `unsupported_schema`，报告旧版本号并关闭两个就绪门禁。更新事件的已读列迁移为 `tutor_read_at`，原时间戳和未读空值随记录保留。角色回执迁移到 `tutor` 和 `registrar`，回执内的角色键同步更新，原入口、状态和证据保留。若旧回执与新键并存，新键优先，原回执留在数据库以供核对。

缺少新版角色文件时，CLI 继续使用已有私人模板。默认 `init` 保留这些路径及内容，显式刷新会生成中性命名的模板。现有角色回执的 `entry` 仍指向原入口。若手动改用新版模板或切换聊天入口，先核对读回再更新该角色回执。现有私有来源清单及接入计划可按脱敏示例更新角色路由键，保留帐号标签及实际入口。

## 截止、别名和共享简报

- `status DIR` 的 `course_aliases` 将原课程名映射到稳定 ASCII 文件夹名。初始化建立 `DIR/courses/<slug>/`，保留显示名与斜杠、非 ASCII 字符。CLI 除 `init` 外可用原名或别名。`__global__` 用于跨课程巡检和校级截止，教学记录仍须归属具体课程。
- `deadline upsert DIR FILE` 接受单个 JSON 对象或数组。`id` 要稳定且唯一，例如使用来源、课程和事件标识。必填 `id, course, type, title, source`。`opens_at, due_at, url` 可留空。时间接受 ISO 8601 的 `Z` 或显式 `±HH:MM`，存储及导出按 UTC 比较。学生状态为 `unknown`、`pending`、`in-progress` 或 `done`。只在本人状态有证据时提供该字段，省略时保留已有状态，新记录默认 `unknown`。
- `deadline list DIR --active-only` 保留未完成且未过期的项，含未知截止。可用 `--course` 筛选。`deadline mark-done DIR ID` 凭学生确认或已核本人状态执行。过期与已完成是两种情况，均保留历史。
- `export-brief DIR --out FILE.md` 用生成时刻按 `<=72h`、`<=7d`、`later`、`archived` 分组，组内按截止排序。未知截止列入 `later`，过期与已完成列入 `archived`。时间显示默认 UTC、精确到秒。用 `--display-offset=+01:00` 或 `--display-offset=-05:00` 指定固定偏移，按实际日期选择夏令时偏移。显示偏移只影响简报文字，分组仍按同一时间点计算。
- 简报的变更表列出 `update.id`、导师已读状态与已有的已读时间。每门课的「学习接续指针」输出 `revision`、`handoff_revision`、`next_question`、`not_yet_verified`、已记录的可选追击字段和最近五个已登记标题。有效交接优先；新增独答使旧交接失效后，使用最新独答的接续字段。标题反映档案登记范围，上课实际停点另核。旧版档案里只有版本号的基线，下一次成功巡检后补齐标题。
- 简报只输出必要接续字段，默认不存原答和分数。填写接续字段时避免混入原答或分数。导出与接收方读回分别验证，分享给经批准的 Google Docs、Notion 或 Web Chat/Gem 前检查正文和链接。导师读到具体变更后，用它的 ID 执行 `ack`。

## 交接块

`import-handoff DIR FILE` 接受 UTF-8 或 UTF-8 BOM 的 JSON 对象，或一个由 `[HANDOFF]` 与 `[/HANDOFF]` 各占一行包围的 JSON 块，允许块内 `json` 代码围栏。正文可以包含其它聊天内容，但同一文件仅导入一个块。

```text
[HANDOFF]
{"id":"demo-tutor-2","course":"Circuits / Tutorial","base_revision":0,"base_handoff_revision":0,"next_question":"用另一组电阻值写出并验证 KCL。","source":"teaching-gem","not_yet_verified":["陌生题无提示独答"],"learning_state":{"module":"KCL","mastery":"partial","errors":["unit"],"review":["单位换算"],"follow_up":"variant"},"pace_mode":"catchup","lecture_checkpoint":"教师公告已确认讲到 KCL；新节仅见已发布资料","deferred_gaps":["单位换算的异题迁移"]}
[/HANDOFF]
```

可选 `learning_state` 每次传当前模块的完整快照，启用后交接顶层只接受本例字段及可选的非空文本 exposure，仅供私有接续，简报不导出此对象。module 为知识点，mastery 用 unverified、partial 或 verified，errors 为 concept、formula、calculation、unit、expression 中的标签列表，review 为待复习知识点列表。follow_up 用 pending（待答）、advance（独验后进阶）、variant（变式）、reteach（重讲）或 prerequisite（补先修）。课堂追赶独立使用 pace_mode。下一题编号和关联原题写入 next_question。脚本校验结构，授权、真实独答与自由文本脱敏由写入方核验。

两项 `base_*` 分别取该课最新简报指针或 `resume` 的 `revision` 与 `handoff_revision`。块内存准确题设或可读入口、未验收项、已见提示和证据位置。可选 `pace_mode` 用 `normal` 或 `catchup`，`lecture_checkpoint` 用文字记录课堂证据及不确定性，`not_yet_verified` 与 `deferred_gaps` 用字符串列表。保留推迟验收项和当前模块之间的区别。完整留档另需明确授权。导入追加历史，同 ID 同内容重试安全。若期间新增原答或新交接，重读并合并后再提交。`resume` 同时读回原答和适用于最新原答的交接，接下来以有效交接中的 `next_question` 为准。

`lecture_checkpoint` 与 `pace_mode` 都可以省略或填 `null`。简报只显示已填写的课堂停点，填写时须提供非空字符串。

## 脱敏来源清单

参考仓库 `examples/sources_manifest.example.json`。课程条目记录显示名、`tier`、待核或已核组别及证据；来源条目记录 `id, type, scope, credential_ref, clean_url, status`，子日历用独立 ID。`credential_ref` 只是本地连接配置的标签。真实清单、`.ics` 地址或原件、邮箱与浏览器 profile 均留私有位置。SQLite v0.1 档案首次打开时补充新表和映射，保留已存原答及基线；旧档中已有的私密内容如需清理，应单独处理。
