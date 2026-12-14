import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";

const tmpData = fs.mkdtempSync(path.join(os.tmpdir(), "tutor-mcp-test-"));
const serverPath = path.resolve("server/index.mjs");

const transport = new StdioClientTransport({
  command: "node",
  args: [serverPath, "--standalone-mastery", `--data-dir=${tmpData}`],
});

const client = new Client({ name: "self-test", version: "0.4.0" }, {});
process.on("exit", () => fs.rmSync(tmpData, {recursive: true, force: true}));
await client.connect(transport);

try {
  const { tools } = await client.listTools();
  const toolNames = tools.map((t) => t.name).sort();
  assert.deepEqual(toolNames, ["get_mastery_state", "render_answer_card", "update_mastery_state"]);

  const renderTool = tools.find((t) => t.name === "render_answer_card");
  assert.equal(renderTool._meta?.ui?.resourceUri, "ui://interactive-tutor/answer-card.html");

  const { resources } = await client.listResources();
  assert.ok(resources.some((r) => r.uri === "ui://interactive-tutor/answer-card.html"));

  const htmlRes = await client.readResource({ uri: "ui://interactive-tutor/answer-card.html" });
  assert.equal(htmlRes.contents[0].mimeType, "text/html;profile=mcp-app");
  assert.ok(htmlRes.contents[0].text.includes("提交答卷"));
  assert.ok(htmlRes.contents[0].text.length > 50000);

  const cardRes = await client.callTool({
    name: "render_answer_card",
    arguments: {
      question_id: "LA-M3-Q1",
      course: "Lineare Algebra (EI) [MA9409]",
      module: "Eigenwerte",
      title: "Charakteristisches Polynom und Eigenräume",
      prompt: "Gegeben sei die Matrix A = [[2, 1], [1, 2]].",
      glossary: [{ term: "Eigenwert", meaning: "特征值" }],
      subquestions: [
        { label: "a)", prompt: "Bestimmen Sie das charakteristische Polynom p_A(λ).", points: 3 },
        { label: "b)", prompt: "Bestimmen Sie alle Eigenwerte und zugehörigen Eigenräume.", points: 5 },
      ],
    },
  });
  assert.equal(cardRes.structuredContent.question_id, "LA-M3-Q1");
  assert.equal(cardRes.structuredContent.subquestions.length, 2);

  const html = htmlRes.contents[0].text;
  assert.match(html, /default-src 'none'/);
  assert.doesNotMatch(html, /<script[^>]+src=|<link[^>]+href=|__APP_BUNDLE__/i);
  assert.ok(!fs.existsSync(path.join(tmpData, "mastery_state.json")));
  const stateFile = path.join(tmpData, "mastery_state.json");
  await client.callTool({
    name: "update_mastery_state",
    arguments: {
      course: "Lineare Algebra (EI) [MA9409]",
      module: "Eigenwerte",
      mastery_status: "partial",
      error_types: ["calculation"],
      review_queue: ["Eigenraum Basisnormierung"],
      next_entry: "LA-M3-Q2 (变式追击)",
      catchup_state: "normal",
      last_question_id: "LA-M3-Q1",

    },
  });

  const readRes = await client.callTool({
    name: "get_mastery_state",
    arguments: { course: "Lineare Algebra (EI) [MA9409]" },
  });
  const parsed = JSON.parse(readRes.content[0].text);
  assert.equal(parsed.data.modules.Eigenwerte.mastery_status, "partial");
  assert.deepEqual(parsed.data.modules.Eigenwerte.error_types, ["calculation"]);
  assert.ok(fs.existsSync(stateFile));

  const rawJson = fs.readFileSync(stateFile, "utf-8");
  assert.ok(!rawJson.includes("score") && !rawJson.includes("answer"));

  const update = { course: "Math", module: "Limits", mastery_status: "partial", next_entry: "Q2" };
  for (const extra of [{ score: 50 }, { answer: "raw" }, { mirror_path: "other.json" }, { module: "__proto__" }, { error_types: ["other"] }, { next_entry: "score: 42" }]) {
    const failed = await client.callTool({ name: "update_mastery_state", arguments: { ...update, ...extra } });
    assert.equal(failed.isError, true);
    assert.equal(fs.readFileSync(stateFile, "utf8"), rawJson);
  }
  fs.writeFileSync(stateFile, "{broken");
  assert.equal((await client.callTool({ name: "update_mastery_state", arguments: update })).isError, true);
  assert.equal(fs.readFileSync(stateFile, "utf8"), "{broken");
  fs.writeFileSync(path.join(tmpData, "campus.sqlite3"), "");
  assert.equal((await client.callTool({ name: "get_mastery_state", arguments: {} })).isError, true);
} finally {
  await client.close();
}
const renderOnly = new Client({ name: "render-only", version: "0.4.0" }, {});
await renderOnly.connect(new StdioClientTransport({command: process.execPath, args: [serverPath]}));
try {
  assert.deepEqual((await renderOnly.listTools()).tools.map(t => t.name), ["render_answer_card"]);
} finally {
  await renderOnly.close();
}
fs.rmSync(tmpData, { recursive: true, force: true });
console.log("ALL MCP APP SELF-TESTS PASSED!");
