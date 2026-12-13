/* No server or live resources. The section extracts are generated from locked inputs. */
"use strict";

const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const { createRequire } = require("node:module");
const path = require("node:path");
const fromTests = createRequire(path.resolve(__dirname, "../../../tests/package.json"));
const playwright = fromTests("playwright");
const source = JSON.parse(execFileSync(process.env.PYTHON || "python3",
  ["-B", "-S", path.join(__dirname, "check.py"), "--fragments"], { encoding: "utf8" }));
const widths = [390, 820, 1280];

function measure(cases) {
  const paragraphs = [...document.querySelectorAll("#viewLegSnippet p")];
  function edge(node, character) {
    const range = document.createRange();
    range.setStart(node, character);
    range.setEnd(node, character + 1);
    const rect = range.getBoundingClientRect();
    if (!rect.width || !rect.height) throw Error("Missing rendered character");
    return { x: rect.x, y: rect.y, h: rect.height };
  }
  return cases.map(({ source, left, label }) => {
    const matches = paragraphs.filter(p => p.textContent.includes(left));
    if (matches.length !== 1) throw Error("Ambiguous instruction " + source);
    const lead = matches[0];
    const part = lead.querySelector(".LegRunOnAmendment") || lead.nextElementSibling;
    if (part.textContent.trim() !== "“" + label) throw Error("Wrong opening " + source);
    const quote = part.querySelector(".LegAmendQuote");
    if (quote.textContent !== "“") throw Error("Missing quote " + source);
    const last = left.split(" ").at(-1);
    const walker = document.createTreeWalker(lead, NodeFilter.SHOW_TEXT);
    const endings = [];
    while (walker.nextNode()) {
      const text = walker.currentNode.data.trimEnd();
      if (text.endsWith(last)) endings.push(edge(walker.currentNode, text.length - 1));
    }
    if (endings.length !== 1) throw Error("Ambiguous final word " + source);
    const end = endings[0];
    const opening = edge(quote.firstChild, 0);
    const sameLine = Math.abs(opening.y - end.y) < Math.min(opening.h, end.h) / 2 && opening.x > end.x;
    if (!sameLine && opening.y < end.y + end.h / 2) throw Error("Indeterminate order " + source);
    return { source, sameParagraph: lead.contains(part), sameLine };
  });
}

// A synthetic comparison confined to the in-memory copy. Keep every non-space
// character, adopting the run-on markup actually observed in sections 8 and 9.
function joinOpening() {
  const text = () => document.body.textContent.replace(/\s+/g, "");
  const original = text();
  const part = document.querySelector("p#p10012");
  const lead = part.previousElementSibling.querySelector(".LegP3Text");
  if (!lead.textContent.trimEnd().endsWith("insert")) throw Error("Wrong comparison paragraph");
  const span = document.createElement("span");
  span.className = "LegRunOnAmendment";
  span.append(...part.childNodes);
  lead.append(" ", span);
  part.remove();
  if (text() !== original) throw Error("Comparison lost text");
}

async function compare(engine) {
  const browser = engine === "chrome" ? await playwright.chromium.launch({ channel: "chrome" })
    : await playwright[engine].launch();
  try {
    const attempted = [];
    const context = await browser.newContext({ offline: true, javaScriptEnabled: false });
    context.on("request", request => attempted.push(request.url()));
    await context.route("**/*", route => route.abort());
    const page = await context.newPage();
    const sameLine = {};
    for (const [name, entry] of Object.entries(source.pages)) {
      const rules = entry.styles.map(k => source.sheets[k]).join("\n");
      const policy = "default-src 'none'; style-src 'unsafe-inline'";
      await page.setContent('<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" ' +
        'content="' + policy + '"><style>' + rules + '</style>' + entry.html);
      for (const width of widths) {
        await page.setViewportSize({ width, height: 900 });
        const readings = await page.evaluate(measure, entry.cases);
        for (const item of readings) {
          assert.equal(item.sameParagraph, name !== "asp-s26");
          if (width === 1280 || name === "asp-s26") assert.equal(item.sameLine, item.sameParagraph);
          (sameLine[item.source] ||= {})[width] = item.sameLine;
        }
      }
      if (name === "asp-s26") {
        await page.evaluate(joinOpening);
        for (const width of widths) {
          await page.setViewportSize({ width, height: 900 });
          const [item] = await page.evaluate(measure, entry.cases);
          assert.equal(item.sameParagraph, true);
          if (width === 1280) assert.equal(item.sameLine, true);
          (sameLine.syntheticJoin ||= {})[width] = item.sameLine;
        }
      }
    }
    await context.close();
    assert.deepEqual(attempted, []);
    assert.equal(Object.keys(sameLine).length, 8);
    return { engine, version: browser.version(), pageRequests: attempted.length, sameLine };
  } finally {
    await browser.close();
  }
}

async function main() {
  const engines = process.argv.length > 2 ? process.argv.slice(2) : ["chromium"];
  const observed = [];
  for (const engine of engines) {
    assert(["chrome", "chromium", "firefox", "webkit"].includes(engine));
    observed.push(await compare(engine));
  }
  console.log(JSON.stringify({
    platform: process.platform, arch: process.arch, node: process.version,
    playwright: fromTests("playwright/package.json").version, observed
  }, null, 2));
}

main().catch(error => { console.error(error); process.exitCode = 1; });
