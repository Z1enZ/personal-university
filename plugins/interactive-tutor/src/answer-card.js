import { rich, diagram, escapeHtml } from "./content.js";
import {
  App,
  applyDocumentTheme,
  applyHostStyleVariables,
} from "@modelcontextprotocol/ext-apps";

const app = new App({ name: "Interactive Tutor Answer Card", version: "0.4.1-dev.2" }, {});

let cardData = null;
let answers = [];
let submitted = false;
let isSending = false;

const rootEl = document.getElementById("app");

function applyThemeFromContext(ctx) {
  if (!ctx) return;
  if (ctx.theme) {
    applyDocumentTheme(ctx.theme);
    document.documentElement.dataset.theme = ctx.theme;
  }
  if (ctx.styles?.variables) {
    applyHostStyleVariables(ctx.styles.variables);
  }
}

function totalPoints(subs) {
  return subs.reduce((sum, sq) => sum + (Number(sq.points) || 0), 0);
}

function filledCount() {
  return answers.filter((v) => v.trim().length > 0).length;
}

function previewMath(value) {
  const html = rich(value);
  return html.includes("<math ") ? html : "";
}

function formatPoints(n) {
  const num = Number(n);
  return String(Number(num.toFixed(8)));
}

function setBanner(kind, text) {
  const el = document.getElementById("status-banner");
  if (!el) return;
  if (!text) {
    el.hidden = true;
    el.textContent = "";
    el.className = "banner";
    return;
  }
  el.hidden = false;
  el.className = `banner banner-${kind}`;
  el.textContent = text;
}

function updateProgressUI() {
  if (!cardData) return;
  const total = cardData.subquestions.length;
  const filled = filledCount();
  const pct = total > 0 ? Math.round((filled / total) * 100) : 0;

  const counterEl = document.getElementById("progress-text");
  if (counterEl) {
    counterEl.textContent = `已填写 ${filled} / ${total} 小问`;
  }

  const barEl = document.getElementById("progress-fill");
  if (barEl) {
    barEl.style.width = `${pct}%`;
  }

  const hintEl = document.getElementById("partial-hint");
  if (hintEl) {
    hintEl.className = filled > 0 && filled < total ? "partial-hint is-partial" : "partial-hint";
    if (cardData.allow_partial === false && filled < total) {
      hintEl.textContent = "本题须完成全部小问。";
    } else if (filled === 0) {
      hintEl.textContent = "交卷前答案已锁定 · 至少填写 1 个小问即可提交";
    } else if (filled < total) {
      hintEl.textContent = `支持部分提交：未填写的 ${total - filled} 小问将记为「未作答」`;
    } else {
      hintEl.textContent = "全部小问已填写，可直接提交由导师逐问批改";
    }
  }

  const submitBtn = document.getElementById("submit-btn");
  if (submitBtn && !submitted) {
    submitBtn.disabled = isSending || filled === 0 || (cardData.allow_partial === false && filled < total);
  }

  cardData.subquestions.forEach((_, idx) => {
    const val = (answers[idx] || "").trim();
    const badge = document.getElementById(`sq-status-${idx}`);
    if (badge) {
      if (val.length > 0) {
        badge.textContent = `已填 · ${val.length} 字`;
        badge.className = "sq-status sq-status-filled";
      } else {
        badge.textContent = "未作答";
        badge.className = "sq-status sq-status-empty";
      }
    }
  });
}

function autoResizeTextarea(ta) {
  ta.style.height = "auto";
  ta.style.height = `${Math.max(88, Math.min(260, ta.scrollHeight))}px`;
}

function buildSubmissionText() {
  const subs = cardData.subquestions;
  const filled = filledCount();
  const lines = [
    `[答卷提交] 题号：${cardData.question_id}`,
    `课程：${cardData.course}｜模块：${cardData.module}`,
    `题目：${cardData.title}`,
  ];
  if (cardData.parent_question_id) {
    lines.push(`关联追击原题：${cardData.parent_question_id}`);
  }
  lines.push(`作答情况：已填写 ${filled}/${subs.length} 小问（总分 ${formatPoints(totalPoints(subs))} 分）`);
  lines.push("");

  subs.forEach((sq, idx) => {
    const raw = answers[idx] || "";
    lines.push(`### ${sq.label}（${formatPoints(sq.points)} 分）`);
    lines.push(raw.trim().length > 0 ? raw : "[未作答]");
    lines.push("");
  });

  lines.push("只批已交小问，未答题保留待验收，不提前揭示关联答案。");
  return lines.join("\n");
}

async function handleSubmit() {
  if (!cardData || isSending || submitted) return;
  const filled = filledCount();
  if (cardData.allow_partial === false && filled < cardData.subquestions.length) {
    setBanner("warning", "本题须完成全部小问。");
    return;
  }
  if (filled === 0) {
    setBanner("warning", "请至少填写一个小问后再提交。");
    return;
  }

  const caps = app.getHostCapabilities();
  if (!caps?.message) {
    setBanner(
      "error",
      "当前展示界面不支持将答卷直接发送回聊天（缺少 message 能力），因此未提交。请在支持聊天的对话内联视图中作答。",
    );
    return;
  }

  isSending = true;
  const inputs = cardData.subquestions.map((_, i) => document.getElementById("sq-input-" + i));
  for (const input of inputs) if (input) input.disabled = true;
  const submitBtn = document.getElementById("submit-btn");
  if (submitBtn) {
    submitBtn.disabled = true;
    submitBtn.textContent = "正在提交...";
  }
  setBanner("", "");

  try {
    const text = buildSubmissionText();
    const res = await app.sendMessage({
      role: "user",
      content: [{ type: "text", text }],
    });

    if (res?.isError) {
      isSending = false;
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.textContent = "提交答卷";
      }
      setBanner("error", "宿主拒绝了答卷消息发送，请稍后重试。");
      return;
    }

    submitted = true;
    isSending = false;
    render();
    setBanner(
      "success",
      `已将答卷（${filled}/${cardData.subquestions.length} 小问）发送至当前聊天，以导师实际收到的内容为准。`,
    );
  } catch (err) {
    isSending = false;
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.textContent = "提交答卷";
    }
    setBanner("error", "未确认送达，请先检查原会话，避免重复提交。");
  } finally {
    if (!submitted) for (const input of inputs) if (input) input.disabled = false;
  }
}

function render() {
  if (!cardData) {
    rootEl.innerHTML = `<div class="loading">正在加载交互式答题卡...</div>`;
    return;
  }

  const subs = cardData.subquestions || [];
  const totalPts = totalPoints(subs);
  const glossaryHtml =
    Array.isArray(cardData.glossary) && cardData.glossary.length > 0
      ? `<div class="glossary">${cardData.glossary
          .map(
            (g) =>
              `<span class="chip"><strong>${escapeHtml(g.term)}</strong>${
                g.meaning ? ` · ${escapeHtml(g.meaning)}` : ""
              }</span>`,
          )
          .join("")}</div>`
      : "";

  const parentBadge = cardData.parent_question_id
    ? `<span class="badge badge-accent">追击题 · 关联 ${escapeHtml(cardData.parent_question_id)}</span>`
    : "";

  const subquestionsHtml = subs
    .map((sq, idx) => {
      const val = answers[idx] ?? "";
      const placeholder =
        sq.placeholder || "写出步骤和结论。公式可用 $...$ 预览";
      return `
        <section class="sq-card">
          <div class="sq-header">
            <div class="sq-title-group">
              <span class="sq-label">${escapeHtml(sq.label)}</span>
              <span class="badge badge-pts">${formatPoints(sq.points)} 分</span>
            </div>
            <span id="sq-status-${idx}" class="sq-status sq-status-empty">未作答</span>
          </div>
          <div class="sq-prompt">${rich(sq.prompt)}</div>
          <textarea
            id="sq-input-${idx}"
            class="sq-input"
            aria-label="${escapeHtml(sq.label)}"
            rows="3"
            placeholder="${escapeHtml(placeholder)}"
            ${submitted ? "disabled" : ""}
          >${escapeHtml(val)}</textarea>
          <div class="math-preview" id="preview-${idx}" aria-label="公式预览">${previewMath(val)}</div>
        </section>
      `;
    })
    .join("");

  rootEl.innerHTML = `
    <div class="shell">
      <header class="card-header">
        <div class="meta-row">
          <span class="badge badge-course">${escapeHtml(cardData.course)}</span>
          <span class="badge badge-module">${escapeHtml(cardData.module)}</span>
          <span class="badge badge-qid">#${escapeHtml(cardData.question_id)}</span>
          ${parentBadge}
        </div>
        <div class="title-row">
          <h1 class="card-title">${escapeHtml(cardData.title)}</h1>
          <div class="score-pill">总分 ${formatPoints(totalPts)} 分</div>
        </div>
      </header>

      <div class="problem-box">
        <div class="problem-text">${rich(cardData.prompt)}</div>
        ${diagram(cardData.diagram)}
        ${glossaryHtml}
      </div>

      <div class="subquestions">${subquestionsHtml}</div>

      <div id="status-banner" role="status" class="banner" hidden></div>

      <footer class="footer">
        <div class="progress-wrap">
          <div class="progress-top">
            <span id="progress-text" class="progress-text">已填写 0 / ${subs.length} 小问</span>
            <span id="partial-hint" class="partial-hint"></span>
          </div>
          <div class="progress-track">
            <div id="progress-fill" class="progress-fill" style="width: 0%"></div>
          </div>
        </div>
        <div class="actions">
          ${
            submitted
              ? `<button id="reopen-btn" type="button" class="btn btn-secondary">修改并补交</button>`
              : `<button id="submit-btn" type="button" class="btn btn-primary" disabled>提交答卷</button>`
          }
        </div>
      </footer>
    </div>
  `;

  subs.forEach((_, idx) => {
    const ta = document.getElementById(`sq-input-${idx}`);
    if (!ta) return;
    autoResizeTextarea(ta);
    ta.addEventListener("input", (e) => {
      answers[idx] = e.target.value;
      const preview = document.getElementById("preview-" + idx);
      if (preview) preview.innerHTML = previewMath(answers[idx]);
      autoResizeTextarea(ta);
      updateProgressUI();
    });
    ta.addEventListener("keydown", (e) => {
      if (!e.isComposing && (e.ctrlKey || e.metaKey) && e.key === "Enter") {
        e.preventDefault();
        handleSubmit();
      }
    });
  });

  const submitBtn = document.getElementById("submit-btn");
  if (submitBtn) {
    submitBtn.addEventListener("click", handleSubmit);
  }

  const reopenBtn = document.getElementById("reopen-btn");
  if (reopenBtn) {
    reopenBtn.addEventListener("click", () => {
      submitted = false;
      render();
      setBanner("info", "已重新解锁作答框，修改完成后可再次点击提交。");
    });
  }

  updateProgressUI();
}

const actions = {
  pending: "继续未答小问", variant: "再练一道变式", reteach: "重新讲解薄弱点",
  prerequisite: "检查先修知识", advance: "进入下一模块",
};
const errorNames = {concept: "概念", formula: "公式", calculation: "计算", unit: "单位", expression: "表达"};

function renderFeedback(data) {
  const done = data.parts.filter(p => p.score !== null);
  const subtotal = key => formatPoints(done.reduce((n, p) => n + p[key], 0));
  const action = actions[data.follow_up];
  const parts = data.parts.map(p => `
    <section class="sq-card">
      <h2 class="sq-label">${escapeHtml(p.label)} · ${p.score === null ? "未作答，待验收" : formatPoints(p.score) + " / " + formatPoints(p.max)}</h2>
      ${p.score === null ? "" : `${p.errors.length ? `<div class="error-types">${p.errors.map(e => errorNames[e]).join(" · ")}</div>` : ""}
        <div class="sq-prompt">${rich(p.feedback)}</div>`}
    </section>`).join("");
  rootEl.innerHTML = `<div class="shell feedback-card">
    <div class="meta-row">
      <span class="badge badge-course">${escapeHtml(data.course)}</span>
      <span class="badge badge-module">${escapeHtml(data.module)}</span>
    </div>
    <h1 class="card-title">逐问批改 · ${escapeHtml(data.question_id)}</h1>
    <p class="feedback-summary">已答 ${done.length} / ${data.parts.length} · 已答小计 ${subtotal("score")} / ${subtotal("max")}</p>
    ${parts}<div id="status-banner" role="status" hidden></div>
    <button class="btn btn-primary" id="follow-up" type="button">${action}</button></div>`;
  const button = document.getElementById("follow-up");
  button.addEventListener("click", async () => {
    if (button.disabled) return;
    if (!app.getHostCapabilities()?.message) return setBanner("error", "宿主不支持回传，未发送。");
    button.disabled = true;
    try {
      const result = await app.sendMessage({ role: "user", content: [{ type: "text",
        text: `[教学接续] ${JSON.stringify({course:data.course, module:data.module, parent_question_id:data.question_id, follow_up:data.follow_up})} 请${action}。` }] });
      if (result?.isError) {
        button.disabled = false;
        setBanner("error", "宿主拒绝请求，请稍后重试。");
      } else setBanner("success", "已请求接续，请在当前对话核对。");
    } catch {
      // A transport failure can occur after delivery. Avoid a duplicate request.
      button.textContent = "送达待核对 · 已锁定重发";
      setBanner("warning", "送达未确认，请先核对当前会话。若未收到，请在会话中直接请求接续。");
    }
  });
}

function loadPayload(payload) {
  if (isSending || !payload || !Array.isArray(payload.subquestions)) return;
  const identity = c => JSON.stringify([c.course, c.module, c.question_id, c.prompt,
    c.diagram ?? null, c.subquestions.map(q => [q.label, q.prompt, q.points])]);
  const sameQuestion = cardData && identity(cardData) === identity(payload);
  cardData = payload;
  if (!sameQuestion || answers.length !== payload.subquestions.length) {
    answers = payload.subquestions.map(() => "");
    submitted = false;
  }
  render();
}

app.ontoolinput = ({ arguments: args }) => {
  if (args && Array.isArray(args.subquestions)) {
    loadPayload(args);
  }
};

app.ontoolresult = (result) => {
  if (result?.structuredContent?.kind === "feedback") {
    renderFeedback(result.structuredContent);
    return;
  }
  if (result?.structuredContent && Array.isArray(result.structuredContent.subquestions)) {
    loadPayload(result.structuredContent);
  }
};

app.onhostcontextchanged = (ctx) => {
  applyThemeFromContext(ctx);
};

async function init() {
  render();
  await app.connect();
  applyThemeFromContext(app.getHostContext());
  const caps = app.getHostCapabilities();
  if (!caps?.message && cardData) {
    setBanner("warning", "提示：当前面板不支持直接发回聊天，请在对话内联区域作答。");
  }
}

init().catch((err) => {
  rootEl.innerHTML = `<div class="banner banner-error">答题卡初始化失败：${escapeHtml(
    err instanceof Error ? err.message : String(err),
  )}</div>`;
});
