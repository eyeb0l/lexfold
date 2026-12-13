/* Click every fragment in the archived Schedule. There is no live site or server. */
"use strict";
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const { createRequire } = require("node:module");
const os = require("node:os");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const fromTests = createRequire(path.resolve(__dirname, "../../../../tests/package.json"));
const playwright = fromTests("playwright");
const fragments = JSON.parse(execFileSync(process.env.PYTHON || "python3",
  ["-B", "-S", path.join(__dirname, "links.py"), "--fragments"], {encoding:"utf8"}));
const { links } = require("./links.json");
const selector = '#viewLegSnippet a[href^="#"]';
const policy = '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'">';

function paragraph(node) {
  let number = "";
  for (const item of document.querySelectorAll('[id], a[href^="#"]')) {
    const match = /^schedule-1-paragraph-(\d+)$/.exec(item.id);
    if (match) number = match[1];
    if (item === node) return number;
  }
  throw Error("Missing node");
}

async function check(engine, pages) {
  const browser = engine === "chrome" ? await playwright.chromium.launch({channel:"chrome"})
    : await playwright[engine].launch();
  try {
    const context = await browser.newContext({javaScriptEnabled:false, offline:true, viewport:{width:1024,height:760}});
    const external = [];
    context.on("request", request => {
      if (!Object.values(pages).includes(request.url().split("#")[0])) external.push(request.url());
    });
    const page = await context.newPage();
    page.setDefaultTimeout(4000);
    await page.goto(pages["2026-12-01"]);
    assert.equal(await page.locator(selector).count(), 0);
    await page.goto(pages.enacted);
    const anchors = page.locator(selector);
    assert.equal(await anchors.count(), 49);
    const crossed = [];
    for (const row of links) {
      // Start without a target, including consecutive links to the same id.
      if (page.url().includes("#")) await page.goto(pages.enacted);
      assert.equal(await page.locator(":target").count(), 0);
      const anchor = anchors.nth(row.ordinal - 1);
      assert.equal(await anchor.evaluate(paragraph), row.origin.split("/")[0]);
      assert.equal(await anchor.textContent(), row.label);
      const fragment = "#" + row.anchor;
      assert.equal(await anchor.getAttribute("href"), fragment);
      await anchor.click();
      const target = page.locator(":target");
      await target.waitFor({state:"visible"});
      assert.equal(new URL(page.url()).hash, fragment);
      assert.equal(await target.count(), 1);
      assert.equal(await target.getAttribute("id"), row.anchor);
      const dest = await target.evaluate(paragraph);
      assert.equal(dest, row.destination.split("/")[0]);
      const visible = await target.evaluate(element => {
        const rect = element.getBoundingClientRect();
        return rect.top < innerHeight && rect.bottom > 0 && rect.left < innerWidth && rect.right > 0;
      });
      assert(visible, "Target outside viewport at link " + row.ordinal);
      if (row.counterpart) {
        assert.equal(dest, "3");
        crossed.push(row.ordinal);
      }
    }
    assert.deepEqual(crossed, Array.from({length:15}, (_,i) => i+17));
    assert.deepEqual(external, []);
    await context.close();
    return {engine,version:browser.version(),enacted:links.length,december:0,crossed,externalRequests:external.length};
  } finally {
    await browser.close();
  }
}

async function main() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(),"lexfold-contributions-"));
  try {
    const pages = {};
    for (const [name,html] of Object.entries(fragments)) {
      const file = path.join(dir, name+".html");
      fs.writeFileSync(file,'<!doctype html><meta charset="utf-8">'+policy+html);
      pages[name] = pathToFileURL(file).href;
    }
    const engines = process.argv.length > 2 ? process.argv.slice(2) : ["chromium"];
    const results = [];
    for (const engine of engines) {
      assert(["chrome", "chromium", "firefox", "webkit"].includes(engine));
      results.push(await check(engine,pages));
    }
    console.log(JSON.stringify({platform:process.platform,arch:process.arch,node:process.version,
      playwright:fromTests("playwright/package.json").version,results},null,2));
  } finally {
    fs.rmSync(dir,{recursive:true,force:true});
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
