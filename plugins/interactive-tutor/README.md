# Interactive Tutor · SEP-1865 MCP App

## 构建与接入

在仓库根目录执行以下命令，使用 Node.js 20 或更高版本。

```sh
cd plugins/interactive-tutor
npm install
npm run build
npm test
```

构建生成 server/index.mjs 与 app/answer-card.html，保留它们的相对位置。支持插件清单和变量替换的宿主（例如 Antigravity）可将构建后的本目录（不含 `node_modules`）放到 `~/.gemini/config/plugins/interactive-tutor/` 后自动发现并加载。其它宿主注册 stdio 服务，命令为 node，首个参数为构建后 index.mjs 的绝对路径。不要把占位变量原样交给不支持它们的宿主。无需公开端口。官方 @modelcontextprotocol/ext-apps 与 esbuild 将 UI 内嵌为单文件，默认 CSP 为 `default-src 'none'`，仅允许内联脚本和样式，不加载外部 CDN。

## 选一个主档案

默认提供 render_answer_card 和 render_feedback_card。配合主 Skill 时由 SQLite 或所选私有主档接续。独立使用且学生授权时，在服务启动参数中追加 `--standalone-mastery` 和 `--data-dir=/absolute/private/folder`，Windows 使用实际绝对路径。此时才提供 get_mastery_state 和 update_mastery_state。停止服务后取消该开关即可停写。插件不写答卷与评分。禁止把它们放进自由文本。旧 conceptual 读作 concept。不要将数据目录、宿主记录或构建缓存提交到仓库。

JSON 与 campus.sqlite3 同目录时拒绝操作。写入使用独占目录和原子替换。异常退出后若锁仍在，先确认所有写入进程已停并备份，再检查并移走遗留锁。损坏的旧档不会被静默重置。

## 客户端验收

工具发现、卡片显示与聊天回传分别核验。用虚构双问题只提交第一问，确认当前对话收到对应题号和第二问未作答标记。宿主缺少消息能力、拒绝或超时时明确报告未核，不把卡片数据、空白横线、选择题或外部页面当作已展示的原生答题卡。学生答案经官方 SDK 的 app.sendMessage 交给当前聊天，聊天记录由宿主管理。自测没有连接真实学校或教学客户端。

## 0.4.1-dev.2 · 交互接口

- 出题用 render_answer_card。题干、小问和输入框支持美元符号包裹的常用 TeX 子集，例如 `$I=\frac{U}{R_1}$`。展示使用 MathML，未支持的语法按原文显示，提交保留原始输入。草稿只在当前组件内存中保留，不保证刷新后恢复。
- 可选 diagram 为 400 × 220 的线段图，示例 `{"alt":"节点与支路","lines":[{"x1":30,"y1":100,"x2":200,"y2":100}],"labels":[{"x":200,"y":92,"text":"A"}]}`。不接受原始 SVG、HTML 或 URL。
- 收到学生真实提交后，导师按预先确定的标准评定，再调用 render_feedback_card。示例 `{"question_id":"Q1","course":"EE","module":"KCL","parts":[{"label":"a","score":1.5,"max":2,"errors":["unit"],"feedback":"方向正确，检查电流单位。"},{"label":"b","score":null,"max":3}],"follow_up":"pending"}`。分数只用于显示，MCP 服务不写档案。宿主可能保留工具参数与聊天内容。
- 按钮经官方 SDK 提交接续请求，导师收到后另发新题或接续未答项。服务本身不判卷、不核对原卷题号或证明独答。客户端需要实际支持 MCP App 显示和消息回传。
