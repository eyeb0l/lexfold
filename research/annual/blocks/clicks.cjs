/* Replay the archived link elements in a browser without executing publisher
   scripts, loading external assets or visiting a live page. */
"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs"), os=require("node:os"), path=require("node:path");
const {createRequire}=require("node:module");
const {execFileSync}=require("node:child_process");
const {pathToFileURL}=require("node:url");
const tests=createRequire(path.resolve(__dirname,"../../../tests/package.json"));
const pw=tests("playwright");
const {rows,illustration}=require("./views.json");

function prepare(temp) {
  execFileSync(process.env.PYTHON || "python3",["-B","-S",path.join(__dirname,"views.py"),"--extract",temp]);
  const batches=new Map();
  for(const row of [...rows,...illustration]) {
    for(const [day,views] of Object.entries(row.editions)) {
      for(const [scope,view] of Object.entries(views)) {
        if(view.status!=="linked")continue;
        const u=new URL(view.source);
        const file=path.join(temp,u.pathname.slice(1).replaceAll("/","-")+".html");
        if(!batches.has(file)) {
          // Remove only the image sources. Even with network access denied,
          // some engines try to fetch the royal crest from the filesystem.
          const body=fs.readFileSync(file,"utf8").replace(/(<img\b[^>]*?)\ssrc="[^"]*"/gi,"$1");
          const policy='<meta http-equiv="Content-Security-Policy" content="default-src \'none\'">';
          fs.writeFileSync(file,'<!doctype html><meta charset="utf-8">'+policy+body);
          batches.set(file,[]);
        }
        batches.get(file).push({day,scope,view,row});
      }
    }
  }
  return batches;
}

async function run(engine,batches) {
  const browser=engine==="chrome" ? await pw.chromium.launch({channel:"chrome"}) : await pw[engine].launch();
  try {
    const context=await browser.newContext({javaScriptEnabled:false,offline:true,viewport:{width:1024,height:760}});
    const external=[];
    const files=new Set([...batches.keys()].map(file=>pathToFileURL(file).href));
    context.on("request",r=>{if(!files.has(r.url().split("#")[0]))external.push(r.url());});
    const page=await context.newPage();
    page.setDefaultTimeout(5000);
    const summary={};
    const selected=[];
    for(const [file,tasks] of batches) {
      const url=pathToFileURL(file).href;
      await page.goto(url);
      for(const {day,scope,view,row} of tasks) {
        const code=row.key+"#"+row.index+" "+day+" "+scope;
        // Clear the preceding fragment, including where the target repeats.
        if(page.url().includes("#"))await page.goto(url+"#");
        assert.equal(await page.locator(":target").count(),0,code);
        assert(/^#p[0-9]+$/.test(view.href),code);
        const a=page.locator('a[href="'+view.href+'"]').nth(view.occurrence);
        assert.equal((await a.textContent()).replace(/\s+/g,""),row.label.replace(/\s+/g,""),code);
        assert.equal(await a.getAttribute("title"),view.title||null,code);
        await a.click();
        await page.waitForURL(url+view.href);
        const target=page.locator(":target");
        assert.equal(await target.count(),1,code);
        assert.equal(await target.getAttribute("id"),row.ref,code);
        const reached=await target.evaluate(t=>{
          const rect=t.getBoundingClientRect();
          const address=[];
          // Markers may be number spans followed by text, not ancestors.
          for(const e of document.querySelectorAll("[id]")) {
            if(e===t)break;
            if(/^(?:section-\w+|schedule-[\w]+-paragraph-\w+)$/.test(e.id))address.push(e.id);
          }
          return {visible:rect.bottom>0 && rect.top<innerHeight && rect.left<innerWidth && rect.right>0,
                  issuer:address.at(-1)};
        });
        assert(reached.visible,code+" target off screen");
        const pathName=new URL(row.destination).pathname;
        const host=pathName.match(/\/(section\/[^/]+|schedule\/[^/]+\/paragraph\/[^/]+)\//)[1].replaceAll("/","-");
        assert.equal(reached.issuer,host,code);
        const key=day+" "+scope;
        summary[key]=(summary[key]||0)+1;
        selected.push(code);
      }
    }
    assert.deepEqual(external,[]);
    assert.equal(new Set(selected).size,139);
    await context.close();
    return {engine,version:browser.version(),successful:selected.length,summary,external:external.length};
  } finally {
    await browser.close();
  }
}

async function main() {
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),"lexfold-quoted-"));
  try {
    const batches=prepare(dir);
    const result=[];
    for(const engine of process.argv.slice(2).length ? process.argv.slice(2) : ["chromium"]) {
      assert(["chrome","chromium","firefox","webkit"].includes(engine));
      result.push(await run(engine,batches));
    }
    console.log(JSON.stringify({host:process.platform,arch:process.arch,node:process.version,
      playwright:tests("playwright/package.json").version,result},null,2));
  } finally { fs.rmSync(dir,{recursive:true,force:true}); }
}
main().catch(err=>{console.error(err);process.exitCode=1;});
