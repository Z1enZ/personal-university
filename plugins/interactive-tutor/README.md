# Interactive Tutor · SEP-1865 MCP App

## 构建与接入

在仓库根目录执行以下命令，使用 Node.js 20 或更高版本。

```sh
cd plugins/interactive-tutor
npm install
npm run build
npm test
```

构建生成 server/index.mjs 与 app/answer-card.html，保留它们的相对位置。支持插件清单和变量替换的宿主可加载本目录。其它宿主注册 stdio 服务，命令为 node，首个参数为构建后 index.mjs 的绝对路径。不要把占位变量原样交给不支持它们的宿主。无需公开端口。官方 @modelcontextprotocol/ext-apps 与 esbuild 将 UI 内嵌为单文件，默认 CSP 为 `default-src 'none'`，仅允许内联脚本和样式，不加载外部 CDN。

## 选一个主档案

默认只提供 render_answer_card。配合主 Skill 时由 SQLite 或所选私有主档接续。独立使用且学生授权时，在服务启动参数中追加 `--standalone-mastery` 和 `--data-dir=/absolute/private/folder`，Windows 使用实际绝对路径。此时才提供 get_mastery_state 和 update_mastery_state。停止服务后取消该开关即可停写。插件不写答卷与评分。禁止把它们放进自由文本。旧 conceptual 读作 concept。不要将数据目录、宿主记录或构建缓存提交到仓库。

JSON 与 campus.sqlite3 同目录时拒绝操作。写入使用独占目录和原子替换。异常退出后若锁仍在，先确认所有写入进程已停并备份，再检查并移走遗留锁。损坏的旧档不会被静默重置。

## 客户端验收

工具发现、卡片显示与聊天回传分别核验。用虚构双问题只提交第一问，确认当前对话收到对应题号和第二问未作答标记。宿主缺少消息能力、拒绝或超时时明确报告未核，不把卡片数据、空白横线、选择题或外部页面当作已展示的原生答题卡。学生答案经官方 SDK 的 app.sendMessage 交给当前聊天，聊天记录由宿主管理。自测没有连接真实学校或教学客户端。
