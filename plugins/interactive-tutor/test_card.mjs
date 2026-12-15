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
assert.match(element("partial-hint").className, /is-partial/);
element("sq-input-1").input({target:{value:"done"}});
assert.doesNotMatch(element("partial-hint").className, /is-partial/);
element("sq-input-1").input({target:{value:""}});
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
import { rich, diagram } from "./src/content.js";
assert.match(rich(String.raw`$\frac{U}{R_1}+\sqrt{x^2}$`), /<mfrac>.*<msub>.*<msqrt>.*<msup>/);
assert.equal(rich(String.raw`$\unknown{x}$`),String.raw`$\unknown{x}$`);
assert.equal(rich("$x^{2$"),"$x^{2$");
assert.ok(!rich("$<img>$").includes("<img"));
assert.ok(!diagram({alt:'"<svg>',lines:[],labels:[{x:0,y:0,text:"<script>"}]}).includes("<script>"));
app.ontoolresult({structuredContent:{...card, course:"EE"}});
assert.ok(!element("app").innerHTML.includes("line1"));
element("sq-input-0").input({target:{value:"$x^2$"}});
assert.match(element("preview-0").innerHTML, /msup/);
app.ontoolresult({structuredContent:{...card, course:"EE"}});
assert.match(element("app").innerHTML,/\$x\^2\$/);
app.ontoolresult({structuredContent:{...card,kind:"feedback", follow_up:"pending",
  parts:[{label:"a",score:1.25,max:2,feedback:"<test>",errors:["unit"]},{label:"b",score:null,max:3}]}});
assert.match(element("app").innerHTML,/小计 1.25 \/ 2/);
assert.match(element("app").innerHTML,/未作答，待验收/);
await Promise.all([element("follow-up").click(), element("follow-up").click()]);
assert.equal(messages.length,3);
assert.match(messages[2].content[0].text, /parent_question_id.*Q2.*pending/);
assert.ok(!messages[2].content[0].text.includes("1.25"));
for (const price of ["成本 $10 和 $20","$10 and $20","$10和$20",String.raw`\$10 and \$20`]) {
  assert.equal(rich(price),price);
}
assert.equal(rich("成本 $10 和 $20，$x$ 与 $I=U/R$").match(/<math /g).length,2);
assert.equal(rich(String.raw`$$x$$ \(y\) \[z\]`).match(/<math /g).length,3);
elements.delete("follow-up");
app.ontoolresult({structuredContent:{...card,kind:"feedback",course:"<EE>",module:"A&B",follow_up:"advance",
  parts:[{label:"a",score:2,max:2,feedback:"OK",errors:[]}] }});
assert.match(element("app").innerHTML,/&lt;EE&gt;[\s\S]*A&amp;B[\s\S]*feedback-summary/);
assert.doesNotMatch(element("app").innerHTML,/error-types/);
const next = element("follow-up");
refused = true;
await next.click();
assert.equal(next.disabled,false);
assert.match(element("status-banner").textContent,/拒绝/);
let attempts = 0;
app.sendMessage = async () => { attempts++; throw new Error("timeout"); };
await next.click();
await next.click();
assert.equal(attempts,1);
assert.equal(next.disabled,true);
assert.match(next.textContent,/锁定/);
assert.match(element("status-banner").textContent,/核对/);
console.log("Card behavior passed (simulated host).");
