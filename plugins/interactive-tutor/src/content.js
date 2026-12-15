// Deliberately small TeX subset. Unknown or invalid expressions remain literal.
export function escapeHtml(value) {
  return String(value ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;")
    .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

const glyphs = new Map(Object.entries({
  alpha:"α", beta:"β", gamma:"γ", theta:"θ", phi:"φ", lambda:"λ", mu:"μ",
  sigma:"σ", pi:"π", omega:"ω", Omega:"Ω", Delta:"Δ", epsilon:"ε", tau:"τ",
  cdot:"·", times:"×", pm:"±", le:"≤", ge:"≥", neq:"≠", approx:"≈",
  infty:"∞", int:"∫", sum:"∑", partial:"∂", to:"→", sin:"sin", cos:"cos", lim:"lim"
}));

function math(source) {
  if (source.length > 1024) throw Error();
  const tokens = source.match(/\\[a-zA-Z]+|\d+(?:\.\d+)?|[^\s]/gu) || [];
  let i = 0;
  function atom(depth) {
    const t = tokens[i++];
    if (!t || depth > 24) throw Error();
    if (t === "{") {
      const body = row(depth + 1);
      if (tokens[i++] !== "}") throw Error();
      return body;
    }
    const group = () => {
      if (tokens[i] !== "{") throw Error();
      return atom(depth + 1);
    };
    if (t === "\\frac") return "<mfrac>" + group() + group() + "</mfrac>";
    if (t === "\\sqrt") return "<msqrt>" + group() + "</msqrt>";
    const v = t.startsWith("\\") ? glyphs.get(t.slice(1)) : t;
    if (!v || !/^[\p{L}\d.,=+*()≤≥≠≈→∞∑∫∂·±×|/−\-]+$/u.test(v)) throw Error();
    const tag = /^\d/.test(v) ? "mn" : /^\p{L}/u.test(v) ? "mi" : "mo";
    return "<"+tag+">"+escapeHtml(v)+"</"+tag+">";
  }
  function row(depth) {
    let body = "";
    while (i < tokens.length && tokens[i] !== "}") {
      const base = atom(depth);
      let sup = "", sub = "";
      while (tokens[i] === "^" || tokens[i] === "_") {
        if (tokens[i++] === "^") {
          if (sup) throw Error();
          sup = atom(depth);
        } else {
          if (sub) throw Error();
          sub = atom(depth);
        }
      }
      const tag = sup && sub ? "msubsup" : sup ? "msup" : sub ? "msub" : "";
      body += tag ? "<"+tag+">"+base+sub+sup+"</"+tag+">" : base;
    }
    if (!body) throw Error();
    return "<mrow>"+body+"</mrow>";
  }
  const result = row(0);
  if (i !== tokens.length) throw Error();
  return result;
}

export function rich(text) {
  const pattern = /\$\$([^$]+)\$\$|(?<![\\$])\$(?![\s$])([^$\n，。；：！？]*?[^\s$\\，。；：！？,;:!？])\$(?![\d$])|\\\((.+?)\\\)|\\\[([\s\S]+?)\\\]/g;
  let output = "", offset = 0;
  for (const match of String(text).matchAll(pattern)) {
    output += escapeHtml(text.slice(offset, match.index));
    const [raw, block, inline, parens, display] = match;
    try {
      const mode = block || display ? "block" : "inline";
      output += '<math display="'+mode+'" aria-label="'+escapeHtml(raw)+'">'+
        math(block || inline || parens || display)+'</math>';
    } catch { output += escapeHtml(raw); }
    offset = match.index + raw.length;
  }
  return output + escapeHtml(text.slice(offset));
}

// No raw SVG, external URLs, styles, or arbitrary attributes.
export function diagram(d) {
  if (!d) return "";
  const alt = escapeHtml(d.alt);
  const lines = d.lines.map(({x1,y1,x2,y2}) =>
    '<line x1="'+Number(x1)+'" y1="'+Number(y1)+'" x2="'+Number(x2)+'" y2="'+Number(y2)+'" stroke="currentColor" stroke-width="2"/>').join("");
  const labels = d.labels.map(({x,y,text}) =>
    '<text x="'+Number(x)+'" y="'+Number(y)+'" fill="currentColor" font-size="16">'+escapeHtml(text)+'</text>').join("");
  return '<figure class="question-diagram"><svg role="img" aria-label="'+alt+
    '" viewBox="0 0 400 220" width="100%">'+lines+labels+'</svg><figcaption>'+alt+'</figcaption></figure>';
}
