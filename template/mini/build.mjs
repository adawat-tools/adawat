#!/usr/bin/env node
/**
 * build.mjs — «نسخة مصغّرة»: صفحة أداة واحدة، ملف HTML واحد، صفر اعتماديات.
 *
 *   node template/mini/build.mjs \
 *     --slug vat-calc \
 *     --title-ar "حاسبة ضريبة القيمة المضافة" --title-en "VAT calculator" \
 *     --desc-ar "..." --desc-en "..." \
 *     --body tool-body.html --js tool.js \
 *     --out mini
 *
 * أو كل الأدوات اللي في template/mini/tools/<slug>/ مرة واحدة:
 *   node template/mini/build.mjs --all --out mini
 *
 * كل أداة عندها فولدر فيه: meta.json + body.html + tool.js
 * المخرَج ملف واحد بيشتغل على أي استضافة (أو حتى بفتحه من الديسك): مفيش
 * ستايل خارجي، مفيش خط خارجي، مفيش طلب شبكة، عربي وإنجليزي، وسيو أساسي.
 */
import { readFileSync, writeFileSync, existsSync, mkdirSync, readdirSync, statSync } from "node:fs";
import { join, dirname, basename } from "node:path";

const HERE = dirname(new URL(import.meta.url).pathname);
const TPL = join(HERE, "mini-site.html");

const argv = process.argv.slice(2);
const args = {};
for (let i = 0; i < argv.length; i++) {
  const a = argv[i];
  if (!a.startsWith("--")) continue;
  const k = a.slice(2);
  if (k === "all") { args.all = true; continue; }
  args[k] = argv[i + 1];
  i++;
}

function die(msg) { console.error("✗ " + msg); process.exit(1); }

function build(meta) {
  const need = ["slug", "title-ar", "title-en", "desc-ar", "desc-en", "body", "js"];
  const missing = need.filter((k) => !meta[k]);
  if (missing.length) die("ناقص: " + missing.map((m) => "--" + m).join(" "));
  if (!existsSync(TPL)) die("مفيش قالب: " + TPL);
  if (!existsSync(meta.body)) die("مفيش ملف الجسم: " + meta.body);
  if (!existsSync(meta.js)) die("مفيش ملف الجافاسكريبت: " + meta.js);

  const body = readFileSync(meta.body, "utf8");
  const js = readFileSync(meta.js, "utf8");
  const contact = meta["contact-url"]
    ? '<a href="' + meta["contact-url"] + '" data-ar="' + (meta["contact-ar"] || "تواصل معانا") + '" data-en="' + (meta["contact-en"] || "Contact us") + '">' + (meta["contact-ar"] || "تواصل معانا") + "</a>"
    : "";
  const fill = {
    "{{SLUG}}": meta.slug,
    "{{TITLE_AR}}": meta["title-ar"],
    "{{TITLE_EN}}": meta["title-en"],
    "{{DESC_AR}}": meta["desc-ar"],
    "{{DESC_EN}}": meta["desc-en"],
    "{{LEAD_AR}}": meta["lead-ar"] || meta["desc-ar"],
    "{{LEAD_EN}}": meta["lead-en"] || meta["desc-en"],
    "{{NOTE_AR}}": meta["note-ar"] || "الحساب بيتم في متصفحك، ومفيش أي بيانات بتتبعت لأي سيرفر.",
    "{{NOTE_EN}}": meta["note-en"] || "Everything is calculated in your browser; no data is sent anywhere.",
    "{{BRAND_AR}}": meta["brand-ar"] || "صندوق الأدوات",
    "{{BRAND_EN}}": meta["brand-en"] || "Adawat",
    "{{ACCENT}}": meta["accent"] || "#0f766e",
    "{{ICON}}": meta["icon"] || "A",
    "{{CANONICAL}}": meta.canonical || "https://adawat-tools.github.io/adawat/mini/" + meta.slug + ".html",
    "{{CONTACT}}": contact,
    "{{BODY}}": body,
    "{{JS}}": js,
  };
  let page = readFileSync(TPL, "utf8");
  for (const [k, v] of Object.entries(fill)) page = page.split(k).join(v);

  // فحوصات: صفحة واحدة، ملف واحد، صفر طلبات شبكة
  const problems = [];
  if (page.includes("{{")) problems.push("فيه مكان فاضي متعبيش: " + (page.match(/\{\{[A-Z_]+\}\}/g) || []).join(", "));
  const h1s = (page.match(/<h1[\s>]/g) || []).length;
  if (h1s !== 1) problems.push("عدد h1 = " + h1s + " (لازم واحد)");
  const ext = page.match(/(?:src|href)="(https?:[^"]+)"/g) || [];
  const allowed = [fill["{{CANONICAL}}"], meta["contact-url"] || ""].filter(Boolean);
  for (const m of ext) {
    const url = m.replace(/^(?:src|href)="/, "").replace(/"$/, "");
    if (!allowed.some((a) => url.startsWith(a.split("?")[0]))) problems.push("طلب خارجي: " + url);
  }
  if (/\bfetch\s*\(|XMLHttpRequest|WebSocket|navigator\.sendBeacon/.test(page)) problems.push("فيه كود بيتصل بالشبكة");
  const arCount = (page.match(/data-ar=/g) || []).length;
  const enCount = (page.match(/data-en=/g) || []).length;
  if (arCount !== enCount) problems.push("عربي/إنجليزي مش متساويين: " + arCount + " / " + enCount);
  if (page.length > 90000) problems.push("الملف كبير: " + page.length + " بايت");

  const out = join(meta.out, meta.slug + ".html");
  mkdirSync(meta.out, { recursive: true });
  writeFileSync(out, page);
  return { out, size: page.length, problems };
}

function fromFolder(dir, out) {
  const metaPath = join(dir, "meta.json");
  if (!existsSync(metaPath)) die("مفيش meta.json في " + dir);
  const meta = JSON.parse(readFileSync(metaPath, "utf8"));
  return build({
    ...meta,
    slug: meta.slug || basename(dir),
    body: join(dir, meta.body || "body.html"),
    js: join(dir, meta.js || "tool.js"),
    out,
  });
}

function gallery(out, built) {
  const rows = built.map((b) => {
    const name = b.slug;
    return '    <li><a href="' + name + '.html">' + b["title-ar"] + ' <span class="en">' + b["title-en"] + "</span></a></li>";
  }).join("\n");
  const html = [
    "<!DOCTYPE html>",
    '<html lang="ar" dir="rtl">',
    "<head>",
    '<meta charset="utf-8">',
    '<meta name="viewport" content="width=device-width,initial-scale=1">',
    "<title>نسخ مصغّرة جاهزة · صندوق الأدوات</title>",
    '<meta name="description" content="نماذج صفحات أداة مصغّرة: صفحة واحدة، أداة واحدة، عربي وإنجليزي، ملف واحد بيتنقل على أي استضافة.">',
    "<style>",
    "body{font-family:'Segoe UI','Noto Kufi Arabic',Tahoma,Arial,sans-serif;background:#f7fafc;color:#0f172a;line-height:1.8;margin:0}",
    ".w{max-width:760px;margin:0 auto;padding:28px 16px}",
    "h1{font-size:24px;margin:0 0 6px}p{color:#5b6577;margin:0 0 18px}",
    "ul{list-style:none;padding:0;margin:0}li{margin:0 0 10px}",
    "a{display:block;background:#fff;border:1px solid #e3e8ef;border-radius:12px;padding:13px 15px;color:#0f766e;text-decoration:none;font-weight:600}",
    "a:hover{border-color:#99d5cd}.en{color:#94a3b8;font-weight:400;font-size:13px}",
    "code{background:#eef4f6;padding:2px 6px;border-radius:6px;font-size:13px}",
    "</style>",
    "</head>",
    "<body><div class=\"w\">",
    "<h1>نسخ مصغّرة جاهزة</h1>",
    "<p>كل صفحة تحت ملف HTML واحد: أداة واحدة، عربي وإنجليزي، بتشتغل أوفلاين، وبتتركب على أي استضافة في دقيقتين.</p>",
    "<ul>",
    rows,
    "</ul>",
    '<p style="margin-top:18px">توليد نسخة جديدة: <code>node template/mini/build.mjs --all --out mini</code> · الخطوات الكاملة والبيع في <code>template/mini/README.md</code></p>',
    "</div></body></html>",
    "",
  ].join("\n");
  writeFileSync(join(out, "index.html"), html);
  return html.length;
}

const outDir = args.out || "mini";
if (args.all) {
  const toolsDir = args.tools || join(HERE, "tools");
  if (!existsSync(toolsDir)) die("مفيش فولدر أدوات: " + toolsDir);
  const dirs = readdirSync(toolsDir).filter((d) => statSync(join(toolsDir, d)).isDirectory());
  const built = [];
  let bad = 0;
  for (const d of dirs) {
    const meta = JSON.parse(readFileSync(join(toolsDir, d, "meta.json"), "utf8"));
    const r = fromFolder(join(toolsDir, d), outDir);
    console.log((r.problems.length ? "✗ " : "✓ ") + d + " → " + r.out + " (" + r.size + " بايت)");
    for (const p of r.problems) { console.log("   - " + p); bad++; }
    built.push({ slug: d, ...meta });
  }
  const g = gallery(outDir, built);
  console.log("✓ فهرس النماذج → " + join(outDir, "index.html") + " (" + g + " بايت)");
  if (bad) { console.error("\nفيه " + bad + " مشكلة، شوف فوق."); process.exit(1); }
  console.log("\n" + built.length + " صفحة جاهزة في " + outDir);
} else {
  const r = build({ ...args, out: outDir });
  console.log((r.problems.length ? "✗ " : "✓ ") + r.out + " (" + r.size + " بايت)");
  for (const p of r.problems) console.log("   - " + p);
  if (r.problems.length) process.exit(1);
}
