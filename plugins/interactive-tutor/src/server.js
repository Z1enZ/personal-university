import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  registerAppResource,
  registerAppTool,
  RESOURCE_MIME_TYPE,
} from "@modelcontextprotocol/ext-apps/server";
import { z } from "zod";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PLUGIN_ROOT = path.resolve(__dirname, "..");
const APP_URI = "ui://interactive-tutor/answer-card.html";

// SQLite projects use render-only. Standalone JSON requires an explicit private directory.
const standalone = process.argv.includes("--standalone-mastery");
const dataDir = process.argv.find(a => a.startsWith("--data-dir="))?.slice(11);
if (standalone && (!dataDir || !path.isAbsolute(dataDir))) {
  throw new Error("Standalone storage requires an absolute --data-dir.");
}
const STATE_FILE = standalone ? path.join(dataDir, "mastery_state.json") : null;

function loadAppHtml() {
  return fs.readFileSync(path.join(PLUGIN_ROOT, "app", "answer-card.html"), "utf8");
}

function checkDirectory() {
  if (fs.existsSync(path.join(dataDir, "campus.sqlite3"))) {
    throw new Error("SQLite workspace detected. Use render-only mode.");
  }
}

function readState() {
  checkDirectory();
  if (!fs.existsSync(STATE_FILE)) return { schema: "mastery-only-v1", courses: {} };
  try {
    if (!fs.lstatSync(STATE_FILE).isFile()) throw new Error();
    return State.parse(JSON.parse(fs.readFileSync(STATE_FILE, "utf8")));
  } catch {
    throw new Error("Invalid mastery state. Original file preserved.");
  }
}

function updateState(change) {
  checkDirectory();
  fs.mkdirSync(dataDir, { recursive: true, mode: 0o700 });
  const lock = STATE_FILE + ".lock";
  fs.mkdirSync(lock);
  const tmp = path.join(lock, "new.json");
  try {
    const state = readState();
    const result = change(state);
    const safe = State.safeParse(state);
    if (!safe.success) throw new Error("Invalid mastery metadata.");
    fs.writeFileSync(tmp, JSON.stringify(safe.data, null, 2) + "\n", { flag: "wx", mode: 0o600 });
    fs.renameSync(tmp, STATE_FILE);
    return result;
  } finally {
    fs.rmSync(tmp, { force: true });
    fs.rmdirSync(lock);
  }
}

const server = new McpServer({
  name: "interactive-tutor",
  version: "0.4.1-dev.2",
});

registerAppResource(
  server,
  "Interactive Tutor Answer Card",
  APP_URI,
  {
    description: "Inline multi-part free-text answer card that submits student answers directly back to the chat.",
    mimeType: RESOURCE_MIME_TYPE,
    _meta: {
      ui: {
        prefersBorder: false,
      },
    },
  },
  async () => ({
    contents: [
      {
        uri: APP_URI,
        mimeType: RESOURCE_MIME_TYPE,
        text: loadAppHtml(),
        _meta: {
          ui: {
            prefersBorder: false,
          },
        },
      },
    ],
  }),
);

const SubquestionSchema = z.object({
  label: z.string().min(1).describe("Subquestion label, e.g. 'a)' or '1.'"),
  prompt: z.string().min(1).describe("Complete subquestion prompt (German exam phrasing allowed)."),
  points: z.number().positive().describe("Points allocated to this subquestion."),
  placeholder: z.string().optional().describe("Short plain-text hint only. No LaTeX, dollar-delimited math, Markdown backticks or solutions. Put math in prompt."),
});

const GlossaryItemSchema = z.object({
  term: z.string().min(1),
  meaning: z.string().optional(),
});

const x = z.number().min(0).max(400);
const y = z.number().min(0).max(220);
const figure = z.strictObject({
  alt: z.string().trim().min(1).max(300),
  lines: z.array(z.strictObject({ x1:x, y1:y, x2:x, y2:y })).min(1).max(256),
  labels: z.array(z.strictObject({ x, y, text:z.string().max(64) })).max(40),
});

registerAppTool(
  server,
  "render_answer_card",
  {
    title: "渲染交互式答题卡",
    description:
      "Render a native inline multi-part free-text answer card in the chat. Each subquestion has its own textarea and point value; clicking Submit sends the student's answers back into the chat for grading. NEVER include solutions or spoilers.",
    inputSchema: {
      question_id: z.string().min(1).describe("Unique question ID, e.g. 'LA-M3-Q1'."),
      parent_question_id: z.string().optional().describe("Parent question ID if this is an adaptive follow-up (追击题)."),
      course: z.string().min(1).describe("Course name, e.g. 'Lineare Algebra (EI) [MA9409]'."),
      module: z.string().min(1).describe("Focused knowledge module."),
      title: z.string().min(1).describe("Independent problem title."),
      prompt: z.string().min(1).describe("Full problem statement / setup without any spoilers or answers."),
      diagram: figure.optional().describe("Optional line drawing in 400 x 220 units. No solutions."),
      glossary: z.array(GlossaryItemSchema).optional().describe("Optional German/domain terms to display as chips."),
      subquestions: z.array(SubquestionSchema).min(1).describe("List of subquestions, each rendered with an independent textarea and points."),
      allow_partial: z.boolean().optional().default(true).describe("Allow submitting with some subquestions left unanswered."),
    },
    _meta: {
      ui: {
        resourceUri: APP_URI,
      },
    },
  },
  async (args) => {
    const card = {
      question_id: args.question_id,
      parent_question_id: args.parent_question_id || null,
      course: args.course,
      module: args.module,
      title: args.title,
      prompt: args.prompt,
      diagram: args.diagram ?? null,
      glossary: args.glossary || [],
      // Textarea hints cannot render math. Drop only the malformed hint.
      subquestions: args.subquestions.map(({placeholder, ...part}) =>
        placeholder?.trim() && !/[`\\\r\n]|\$[^$]+\$/u.test(placeholder)
          ? {...part, placeholder: placeholder.trim()} : part),
      allow_partial: args.allow_partial ?? true,
    };

    const totalPts = card.subquestions.reduce((acc, q) => acc + q.points, 0);
    return {
      content: [
        {
          type: "text",
          text: `已返回答题卡数据，显示与回传待宿主确认 #${card.question_id}（${card.course} · ${card.module}，共 ${card.subquestions.length} 小问，总分 ${totalPts} 分）。请等待学生提交答卷后再逐小问批改，交卷前严禁泄露答案或关键推导。`,
        },
      ],
      structuredContent: card,
    };
  },
);

const ErrorTypeEnum = z.enum([
  "concept",
  "formula",
  "calculation",
  "unit",
  "expression",
]);

// Separate call after the tutor has received and graded a submission.
// This tool neither accepts raw answers nor writes scores into the learning archive.
const gradePart = z.strictObject({
  label: z.string().trim().min(1).max(60),
  max: z.number().positive(),
  score: z.number().nonnegative().nullable(),
  feedback: z.string().trim().min(1).max(4000).optional(),
  errors: z.array(ErrorTypeEnum).max(5).default([]),
});

registerAppTool(server, "render_feedback_card", {
  title: "显示逐问批改与追练入口",
  description: "Only after actual submission. Tutor supplies rubric scores and step feedback. Use null and no feedback for unanswered parts. Do not send raw answers or reveal pending solutions.",
  inputSchema: z.strictObject({
    question_id: z.string().trim().min(1).max(100),
    course: z.string().trim().min(1).max(150),
    module: z.string().trim().min(1).max(150),
    parts: z.array(gradePart).min(1).max(40),
    follow_up: z.enum(["advance", "variant", "reteach", "prerequisite", "pending"]),
  }),
  _meta: { ui: { resourceUri: APP_URI } },
}, async args => {
  const answered = args.parts.filter(p => p.score !== null);
  const partial = answered.length !== args.parts.length;
  if (!answered.length || new Set(args.parts.map(p => p.label)).size !== args.parts.length ||
      args.parts.some(p => p.score === null ? p.feedback || p.errors.length : p.score > p.max || !p.feedback) ||
      (partial !== (args.follow_up === "pending"))) {
    return {isError: true, content: [{type: "text", text: "检查小问编号、分值与反馈。仅部分交卷须用 pending，全答时请选择其他接续动作，未答项不得评分或给出解析。"}]};
  }
  return {
    structuredContent: {kind: "feedback", ...args},
    content: [{type: "text", text: "已返回批改卡数据，等待学生选择下一步。"}],
  };
});

const MasteryStatusEnum = z.enum([
  "unverified",
  "in_progress",
  "partial",
  "mastered",
]);

const CatchupStateEnum = z.enum(["normal", "catchup", "blocked"]);

const label = z.string().trim().min(1).max(240)
  .refine(v => !Object.hasOwn(Object.prototype, v) && !/[\r\n]|https?:|@|(?:token|sesskey|password)\s*=|(?:score|answer|得分|原答)\s*[:：=]/i.test(v));
const moduleState = z.strictObject({
  mastery_status: MasteryStatusEnum,
  error_types: z.array(z.preprocess(v => v === "conceptual" ? "concept" : v, ErrorTypeEnum)),
  last_question_id: label.nullable(),
  updated_at: z.iso.datetime(),
});
const State = z.strictObject({
  schema: z.literal("mastery-only-v1"),
  courses: z.record(label, z.strictObject({
    modules: z.record(label, moduleState),
    review_queue: z.array(label),
    next_entry: label,
    catchup_state: CatchupStateEnum,
    updated_at: z.iso.datetime(),
  })),
  updated_at: z.iso.datetime().optional(),
});

if (standalone) {
  server.registerTool(
    "update_mastery_state",
    {
      title: "更新学习掌握状态（仅存掌握态与错因）",
      description:
        "Persist ONLY authorized mastery status, error types, review queue, next teaching entry, and catchup state. Raw student answers and numeric scores are intentionally NOT accepted or persisted.",
      inputSchema: z.strictObject({
        course: label.describe("Course name."),
        module: label.describe("Knowledge module name."),
        mastery_status: MasteryStatusEnum.describe("Verified mastery status for this module."),
        error_types: z.array(ErrorTypeEnum).default([]).describe("Observed error categories only (no raw answers or scores)."),
        review_queue: z.array(label).default([]).describe("Specific concepts/prerequisites queued for review."),
        next_entry: label.describe("Exact next module, topic, or follow-up question entry."),
        catchup_state: CatchupStateEnum.default("normal").describe("Current adaptive catchup state."),
        last_question_id: label.optional().describe("Unique ID of the last verified question."),

      }),
    },
    async (args) => {
      return updateState(state => {
        const now = new Date().toISOString();
        if (!state.courses[args.course]) {
          state.courses[args.course] = {
            modules: {},
            review_queue: [],
            next_entry: args.next_entry,
            catchup_state: args.catchup_state,
            updated_at: now,
          };
        }
        const courseRec = state.courses[args.course];
        courseRec.modules[args.module] = {
          mastery_status: args.mastery_status,
          error_types: Array.from(new Set(args.error_types)),
          last_question_id: args.last_question_id || null,
          updated_at: now,
        };
        courseRec.review_queue = Array.from(new Set(args.review_queue));
        courseRec.next_entry = args.next_entry;
        courseRec.catchup_state = args.catchup_state;
        courseRec.updated_at = now;
        state.updated_at = now;

        return {
          content: [
            {
              type: "text",
              text: JSON.stringify(
                {
                  ok: true,
                  storage: "mastery-only",
                  course: args.course,
                  module: args.module,
                  record: courseRec.modules[args.module],
                  next_entry: courseRec.next_entry,
                  catchup_state: courseRec.catchup_state,
                },
                null,
                2,
              ),
            },
          ],
        };
      });
    },
  );

  server.registerTool(
    "get_mastery_state",
    {
      title: "读取学习掌握状态",
      description: "Read current persisted mastery state (mastery status, error types, review queue, next entry, catchup state).",
      inputSchema: z.strictObject({
        course: label.optional().describe("Optional course filter."),
      }),
    },
    async ({ course }) => {
      const state = readState();
      const out = course ? { course, data: state.courses[course] || null } : state;
      return {
        content: [
          {
            type: "text",
            text: JSON.stringify(out, null, 2),
          },
        ],
      };
    },
  );
}

const transport = new StdioServerTransport();
await server.connect(transport);
