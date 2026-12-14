---
name: personal-university-bootstrap
description: Build, verify, repair, or extend a personal university study project for TUM or LMU students, with an interactive tutor for 交互式教学、独立作答、分项批改与错题追练, a registrar for academic alerts, a course-material coordinator, a reviewer, and a handoff role. Use for shared study records, recurring checks, or requests to set up a personal university, 学习团队, Moodle巡检, or 自动化学习项目.
---

# 搭建个人大学

把学生的搭建请求执行到可验证的工作状态。按 [搭建与核验](references/bootstrap.md) 选择宿主能力、建立学生空间、连接来源、试跑、登记定时任务和回读证据。实现角色时先读 [角色与交接](references/roles.md)。连接学校来源时读 [校园接入](references/campus-sources.md)。

教学、出题或批改时先读[交互式教学导师](references/interactive-tutor.md)和导师角色。只请求教学时直接授课，无需启动校园接入。学习档案写入须有授权，默认 mastery-only，另行授权才可 full-private。已有 SQLite 工作区时可选 SEP-1865 MCP App 仅渲染原生答题卡，不再写 JSON。缺少组件时明示限制。

1. 首次进入空白工作区，或已有工作区尚未完成就绪度检查时，执行[交互式自主接口选择向导](references/onboarding-wizard.md) 的五阶段状态机。先静默探测，再一次收集六槽位选择，从已存断点续接。用户的一句搭建请求即可启动。已有工作区先以 `doctor DIR` 只读检查，按报告及最新路由修复。单纯导入或演练只做相应操作。
2. 发现当前宿主真实可调用的项目、会话、持久档案、定时任务与连接能力。可创建独立角色入口时直接创建，否则建立同一项目中可调用的角色配置并验证分派。保存每个入口的实际路径或 ID，未知记待核。
3. 用 `python <skill-directory>/scripts/campus.py init <student-directory> --school TUM --term 2026-WiSe --course "课程名称"` 初始化可写本地空间。替换示例参数，`--course` 可重复。纯网页宿主按 [档案与配置](references/state.md) 在可持久读写的私有位置建立等价档案。先回读，再报告建成。
4. 实测学生授权的 Moodle、邮件、日历入口。本人登录或确认由学生完成。每个课程和来源分别记录公告、日期和文件内容的覆盖情况。写入第一次基线，验证导师能读到登记的更新。
5. 按向导逐接口实读并验证消费方回读，运行 `doctor DIR`。依据[定时任务提示词](references/scheduled-tasks.md) 生成所选用途的提示词。首次注册按稳定用途查重、初始暂停，按授权启用并回读首轮实际执行、提醒及下次运行。所有任务每轮动态读取唯一状态及当前入口，正常导师换代沿同一入口接续。再跑 doctor，只让已验收的分支持续运行。缺调度能力时保留可恢复配置及手动教学入口。
6. 审查官验证「校园变化→共享档案→导师读取→独答及分项批改→交接复读」，并区分现场实测与离线演练。用证据报告已经跑通和待启用的功能。下一次进入从共享档案和最新证据继续。

高频教学可在学生常用的 Web Chat 或 Gem 进行。用 `export-brief` 生成课务简报，授权后同步并在接收方回读。用 `import-handoff` 收回停点，按 `resume` 中的两个修订号核对新旧。启用多账号前按 [搭建与核验](references/bootstrap.md) 明确读写方。登录凭据和订阅令牌留在凭据系统，独答原件默认不归档。
