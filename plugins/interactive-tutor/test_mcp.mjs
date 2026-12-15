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

const client = new Client({ name: "self-test", version: "0.4.1-dev.2" }, {});
process.on("exit", () => fs.rmSync(tmpData, {recursive: true, force: true}));
await client.connect(transport);

try {
  const { tools } = await client.listTools();
  const toolNames = tools.map((t) => t.name).sort();
  assert.deepEqual(toolNames, ["get_mastery_state", "render_answer_card", "render_feedback_card", "update_mastery_state"]);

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

  const part = { label:"a", score:1.25, max:2, feedback:"正确选式，检查单位", errors:["unit"] };
  const blank = { label:"b", score:null, max:3 };
  const feedback = {question_id:"Q1", course:"EE", module:"KCL", parts:[part, blank], follow_up:"pending"};
  const grade = args => client.callTool({ name:"render_feedback_card", arguments:{...feedback,...args}});
  assert.equal((await grade({})).structuredContent.kind, "feedback");
  for (const score of [0, 1.25, 2]) {
    const parts = [{...part,score}];
    assert.equal((await grade({parts})).isError,true);
    assert.equal((await grade({parts,follow_up:"variant"})).structuredContent.kind,"feedback");
  }
  for (const bad of [{parts:[blank]}, {parts:[part,part]}, {parts:[{...part,score:3}]},
    {parts:[part,{...blank,feedback:"spoiler"}]}, {follow_up:"advance"}, {answer:"raw"}]) {
    assert.equal((await grade(bad)).isError,true);
  }
  const request = cardRes.structuredContent;
  const { parent_question_id, ...base } = request;
  const hintCard = placeholder => client.callTool({name:"render_answer_card", arguments:{
    ...base, diagram: undefined, subquestions: [{...base.subquestions[0], placeholder}, base.subquestions[1]]
  }});
  for (const hint of ["\\frac{U}{R}", "$x$", "`x`", "\\(x\\)", "  "]) {
    const card = (await hintCard(hint)).structuredContent;
    assert.deepEqual(card.subquestions, base.subquestions);
  }
  for (const hint of ["写出单位 Ω", "Zeige den Rechenweg.", "Budget $10"]) {
    assert.equal((await hintCard(hint)).structuredContent.subquestions[0].placeholder,hint);
  }
  const diagram = { alt:"node", lines:[{x1:0,y1:1,x2:30,y2:1}], labels:[] };
  const drawing = d => client.callTool({name:"render_answer_card", arguments:{...base, diagram:d}});
  assert.deepEqual((await drawing(diagram)).structuredContent.diagram,diagram);
  assert.equal((await drawing({...diagram,html:"script"})).isError,true);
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
const renderOnly = new Client({ name: "render-only", version: "0.4.1-dev.2" }, {});
await renderOnly.connect(new StdioClientTransport({command: process.execPath, args: [serverPath]}));
try {
  assert.deepEqual((await renderOnly.listTools()).tools.map(t => t.name), ["render_answer_card", "render_feedback_card"]);
} finally {
  await renderOnly.close();
}
fs.rmSync(tmpData, { recursive: true, force: true });
console.log("ALL MCP APP SELF-TESTS PASSED!");
