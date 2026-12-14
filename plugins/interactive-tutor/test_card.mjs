// Exercise UI behavior without a browser or sending messages outside this process.
import assert from "node:assert/strict";
import { build } from "esbuild";
import vm from "node:vm";

const { outputFiles } = await build({
  entryPoints: ["src/answer-card.js"], bundle: true, write: false, format: "cjs",
  external: ["@modelcontextprotocol/ext-apps"],
});
const elements = new Map();
function element(id) {
  if (!elements.has(id)) elements.set(id, {
    style: {}, scrollHeight: 88,
    addEventListener(name, callback) { this[name] = callback; },
  });
  return elements.get(id);
}
let app, supported = true, refused = false;
const messages = [];
class FakeApp {
  constructor() { app = this; }
  async connect() {}
  getHostContext() { return {}; }
  getHostCapabilities() { return supported ? {message: {}} : {}; }
  async sendMessage(message) { messages.push(message); return {isError: refused}; }
}
vm.runInNewContext(outputFiles[0].text, {
  document: { getElementById: element },
  require(name) {
    assert.equal(name, "@modelcontextprotocol/ext-apps");
    return { App: FakeApp };
  },
});
await Promise.resolve();
const card = {question_id: "Q2", parent_question_id: "Q1", title: "<sample>", prompt: "P",
  course: "Math", module: "Limits", subquestions: [
    {label: "a", points: 2, prompt: "A"}, {label: "b", points: 3, prompt: "B"},
  ]};
app.ontoolresult({structuredContent: card});
assert.equal(element("app").innerHTML.match(/<textarea/g).length, 2);
assert.match(element("app").innerHTML, /&lt;sample&gt;/);
const submit = () => element("submit-btn").click();
await submit();
assert.equal(messages.length, 0);
element("sq-input-0").input({target: {value: "line1\nline2"}});
assert.match(element("progress-text").textContent, /1 \/ 2/);
supported = false;
await submit();
assert.equal(messages.length, 0);
assert.match(element("status-banner").textContent, /未提交/);
supported = true;
refused = true;
await submit();
assert.match(element("status-banner").textContent, /拒绝/);
assert.equal(element("sq-input-0").disabled, false);
refused = false;
await Promise.all([submit(), submit()]);
assert.equal(messages.length, 2);
assert.equal(messages[1].role, "user");
assert.match(messages[1].content[0].text, /Q2[\s\S]*Q1[\s\S]*line1\nline2[\s\S]*未作答/);
assert.match(element("status-banner").textContent, /已将答卷/);
console.log("Card behavior passed (simulated host).");
