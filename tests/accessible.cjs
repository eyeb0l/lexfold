/* The same checks on local HTML, XHTML and print masters. */
"use strict";
const axe=require("axe-core");
const tags=["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa"];

async function inspect(page){
  if(!await page.evaluate(()=>Boolean(window.axe))) await page.evaluate(axe.source);
  return page.evaluate(async tags=>{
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
}

module.exports={inspect,tags,version:axe.version};
