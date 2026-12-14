import fs from "node:fs";
import path from "node:path";
import { build } from "esbuild";

const ROOT = path.resolve(".");
fs.mkdirSync(path.join(ROOT, "app"), { recursive: true });
fs.mkdirSync(path.join(ROOT, "server"), { recursive: true });

// 1. Bundle browser UI with @modelcontextprotocol/ext-apps into single self-contained HTML
//    (Passes strict `default-src 'none'` CSP; never use external CDNs.)
const uiResult = await build({
  entryPoints: [path.join(ROOT, "src", "answer-card.js")],
  bundle: true,
  format: "iife",
  platform: "browser",
  target: ["es2020"],
  charset: "utf8",
  minify: true,
  write: false,
});

const jsCode = uiResult.outputFiles[0].text.replace(/<\/script/gi, "<\\/script");
const template = fs.readFileSync(
  path.join(ROOT, "src", "answer-card.template.html"),
  "utf-8",
);
const finalHtml = template.replace("/*__APP_BUNDLE__*/", () => jsCode);
fs.writeFileSync(path.join(ROOT, "app", "answer-card.html"), finalHtml, "utf-8");

// 2. Bundle MCP stdio server into single self-contained ESM file
await build({
  entryPoints: [path.join(ROOT, "src", "server.js")],
  bundle: true,
  format: "esm",
  platform: "node",
  target: ["node20"],
  banner: {
    js: 'import { createRequire } from "node:module"; const require = createRequire(import.meta.url);',
  },
  outfile: path.join(ROOT, "server", "index.mjs"),
});

console.log("Built app HTML:", fs.statSync(path.join(ROOT, "app", "answer-card.html")).size, "bytes");
console.log("Built server ESM:", fs.statSync(path.join(ROOT, "server", "index.mjs")).size, "bytes");
