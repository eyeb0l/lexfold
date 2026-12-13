/* Load the static files with the network disabled. Check layout with every
   disclosure available, including rows on later pages of a collection. */
"use strict";
const {selected,launch,reader,visit,fontsReady,report} = require("./browser-kit.cjs");
const fs = require("node:fs");
const axe = require("axe-core");
const engine = process.argv[2] || "chromium";
const widths = (process.env.LEXFOLD_WIDTHS || "320,390,820,1280").split(",").map(Number);
const accessible = process.argv.includes("--axe");
const scripting = !process.argv.includes("--no-js");
const opened = process.argv.includes("--expanded");
const tags = ["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa"];

async function run() {
  const errors=[];
  const browser=await launch(engine);
  const results={engine,version:browser.version(),scripting,widths,expanded:opened,pages:0,views:0,
    audit:accessible?{axe:axe.version,tags,automated:0,needsReview:{}}:null,errors};
  const queue=selected.slice();
  if(!scripting && accessible) throw Error("Use --axe on a script-enabled run");
  try {
    async function scan() {
      const page=await reader(browser,errors,{javaScriptEnabled:scripting});
      while(queue.length) {
        const name=queue.shift();
        try {
          await visit(page,name);
          if(opened) await page.evaluate(()=>{
            document.querySelectorAll("[data-item]").forEach(e=>{e.hidden=false;});
            document.querySelectorAll("details").forEach(e=>{e.open=true;});
          });
          for(const width of widths) {
            await page.setViewportSize({width,height:width<500?846:980});
            await fontsReady(page);
            const info=await page.evaluate(()=>{
              const root=document.documentElement;
              const over=root.scrollWidth-root.clientWidth;
              const outliers=over>1 ? [...document.querySelectorAll("body *")].filter(e=>{
                const r=e.getBoundingClientRect();
                return r.width && r.right>root.clientWidth+1 && !e.closest(".sr");
              }).slice(0,4).map(e=>[e.localName,e.id,e.classList.value.slice(0,60),Math.round(e.getBoundingClientRect().right)]) : [];
              const wc=document.querySelectorAll("main h1").length;
              const font=Array.from(document.fonts).filter(f=>f.status==="error").map(f=>f.family);
              const broken=Array.from(document.images).filter(i=>i.complete && !i.naturalWidth).map(i=>i.getAttribute("src"));
              return {over,outliers,wc,font,broken};
            });
            results.views++;
            if(info.over>1 || info.wc!==1 || info.font.length || info.broken.length) errors.push([name,width,"layout",info]);
            if(accessible) {
              if(!await page.evaluate(()=>Boolean(window.axe))) await page.evaluate(axe.source);
              const checked=await page.evaluate(async tags=>{
                // No cross-origin requests for a second copy of the local CSS.
                // axe still uses computed styles and the rendered DOM.
                const r=await axe.run(document,{preload:false,runOnly:{type:"tag",values:tags},
                  resultTypes:["violations","incomplete"]});
                const summarise=items=>items.map(v=>({id:v.id,n:v.nodes.length,
                  example:v.nodes[0].target,targets:v.nodes.map(n=>n.target),
                  reason:v.nodes[0].failureSummary?.slice(0,330)}));
                const issues=summarise(r.violations);
                const manual=summarise(r.incomplete.filter(check=>check.id!=="color-contrast"));
                // A scrollable table can put a cell across the viewport edge.
                // Retest these cells in view, without changing any of the styles.
                const contrast=r.incomplete.find(check=>check.id==="color-contrast");
                let retested=0;
                for(const node of contrast?.nodes||[]) {
                  const item=document.querySelector(node.target[0]);
                  if(!item) throw Error("Missing contrast target "+node.target[0]);
                  item.scrollIntoView({block:"center",inline:"center",behavior:"instant"});
                  const retest=await axe.run(item,{preload:false,runOnly:["color-contrast"]});
                  issues.push(...summarise(retest.violations));
                  manual.push(...summarise(retest.incomplete));
                  if(!retest.passes.length && !retest.violations.length && !retest.incomplete.length) {
                    manual.push({id:"color-contrast",n:1,example:node.target,reason:"No positive result after scrolling"});
                  }
                  retested++;
                }
                return {issues,manual,retested};
              },tags);
              results.audit.automated++;
              if(checked.retested) (results.audit.retestedInView||=[]).push([name,width,checked.retested]);
              if(checked.issues.length) errors.push([name,width,"axe",checked.issues]);
              for(const c of checked.manual) {
                const group=results.audit.needsReview[c.id] ||= [];
                group.push([name,width,c.n,c.example,c.reason]);
              }
            }
          }
          results.pages++;
          if(process.env.LEXFOLD_PROGRESS) {
            fs.writeFileSync(process.env.LEXFOLD_PROGRESS,JSON.stringify({...results,last:name},null,2)+"\n");
          }
          if(results.pages%25===0) console.error(engine,results.pages,"pages",errors.length,"errors");
        } catch(e) {
          errors.push([name,"check interrupted",e.message.slice(0,450)]);
        }
      }
      await page.context().close();
    }
    await Promise.all(Array.from({length:Math.min(queue.length, Number(process.env.LEXFOLD_WORKERS||2))},scan));
    if(results.pages!==selected.length || results.views!==selected.length*widths.length) errors.push(["incomplete scan"]);
    report(results);
  } finally {
    await browser.close();
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
