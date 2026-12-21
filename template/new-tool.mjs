#!/usr/bin/env node
/**
 * new-tool.mjs — build one single-page tool on the site from the template.
 *
 *   node template/new-tool.mjs \
 *     --site . \
 *     --slug vat-calc \
 *     --title-ar "حاسبة ضريبة القيمة المضافة" --title-en "VAT calculator" \
 *     --desc-ar "..." --desc-en "..." \
 *     --lead-ar "..." --lead-en "..." \
 *     --body tool-body.html --js tool.js [--css tool.css] \
 *     --spec-ar "حاسبات" --spec-en "Calculators"
 *
 * It writes tools/<slug>.html from template/tool-page.html and adds a card to
 * index.html (skipped if the card is already there). Nothing else is touched.
 */
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { join } from "node:path";

const args = {};
for (let i = 2; i < process.argv.length; i += 2) {
  const k = process.argv[i].replace(/^--/, "");
  args[k] = process.argv[i + 1];
}

const need = ["site", "slug", "title-ar", "title-en", "desc-ar", "desc-en", "body", "js"];
const missing = need.filter((k) => !args[k]);
if (missing.length) {
  console.error("missing: " + missing.map((m) => "--" + m).join(" "));
  process.exit(1);
}

const site = args.site;
const read = (p) => readFileSync(p, "utf8");
const tpl = read(join(site, "template", "tool-page.html"));

const fill = {
  "{{SLUG}}": args.slug,
  "{{TITLE_AR}}": args["title-ar"],
  "{{TITLE_EN}}": args["title-en"],
  "{{DESC_AR}}": args["desc-ar"],
  "{{DESC_EN}}": args["desc-en"],
  "{{LEAD_AR}}": args["lead-ar"] || args["desc-ar"],
  "{{LEAD_EN}}": args["lead-en"] || args["desc-en"],
  "{{FOOT_AR}}": args["foot-ar"] || "أداة مجانية تعمل داخل متصفحك · صندوق الأدوات",
  "{{FOOT_EN}}": args["foot-en"] || "A free tool that runs in your browser · Adawat",
  "{{BODY}}": read(args.body),
  "{{JS}}": read(args.js),
  "{{CSS}}": args.css && existsSync(args.css) ? read(args.css) : "",
};

let page = tpl;
for (const [k, v] of Object.entries(fill)) page = page.split(k).join(v);
const out = join(site, "tools", args.slug + ".html");
writeFileSync(out, page);
console.log("wrote", out, page.length, "bytes");

// card on the index
const idxPath = join(site, "index.html");
let idx = read(idxPath);
if (idx.includes('href="tools/' + args.slug + '.html"')) {
  console.log("index already links it");
} else {
  const card = [
    '    <a class="card" href="tools/' + args.slug + '.html">',
    '      <div class="ico"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16"/><path d="M4 12h16"/><path d="M4 17h10"/></svg></div>',
    '      <h3 data-ar="' + args["title-ar"] + '" data-en="' + args["title-en"] + '">' + args["title-ar"] + "</h3>",
    '      <p data-ar="' + args["desc-ar"] + '" data-en="' + args["desc-en"] + '">' + args["desc-ar"] + "</p>",
    '      <div class="spec" data-ar="' + (args["spec-ar"] || "أدوات") + '" data-en="' + (args["spec-en"] || "Tools") + '">' + (args["spec-ar"] || "أدوات") + "</div>",
    "    </a>",
    "",
  ].join("\n");
  const anchor = '    <a class="card" href="tools/';
  const at = idx.indexOf(anchor);
  if (at < 0) {
    console.log("no card anchor in index.html, card not added");
  } else {
    idx = idx.slice(0, at) + card + idx.slice(at);
    writeFileSync(idxPath, idx);
    console.log("card added to index.html");
  }
}
