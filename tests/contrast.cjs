/* Independent follow-up to layout.cjs --expanded --axe. Check every Act table
   and the unresolved selectors from the recorded run in one offline tab. */
"use strict";
const {fs,path,site,launch,reader,fontsReady,report,assert}=require("./browser-kit.cjs");
const {pathToFileURL}=require("node:url");
const {gunzipSync}=require("node:zlib");
const {createHash}=require("node:crypto");
const axe=require("axe-core");
const engine=process.argv[2]||"chromium";
const root=process.env.LEXFOLD_ACT_SITE||site;
const inventory=require("../research/annual/display/fidelity/results.json").readings;
const names=process.env.LEXFOLD_PAGES ? process.env.LEXFOLD_PAGES.split(",") : Object.keys(inventory).map(s=>s.slice(0,-5));
const baseline=path.join(__dirname,"../research/annual/display/fidelity/contrast/layout.json.gz");
const source=process.env.LEXFOLD_REVIEW ? fs.readFileSync(process.env.LEXFOLD_REVIEW) : gunzipSync(fs.readFileSync(baseline));
const digest=createHash("sha256").update(source).digest("hex");
if(!process.env.LEXFOLD_REVIEW) assert.equal(digest,"0244942d46d23c8eac66910210f86be8b0f487c62f4910e1f1ec5b031b24998a");
const previous=JSON.parse(source);
const widths=(process.env.LEXFOLD_WIDTHS||previous.widths.join(",")).split(",").map(Number);
// Tables, account rows, non-empty amounts, original data cells.
const supply={"act-ukpga-6":[56,281,506,1179],"act-ukpga-19":[58,291,524,1222]};
assert(["chrome","chromium"].includes(engine));
assert(names.length && names.every(n=>inventory[n+".html"]));
assert(widths.length && widths.every(w=>Number.isInteger(w)&&w>0));
assert(previous.scripting && previous.expanded && previous.audit?.needsReview);

// Only solid sRGB colours are modelled. Refuse compositing effects that this
// test cannot resolve. Use the small-text threshold for every size.
function inspect(selectors) {
  const targets=new Set(selectors.map(selector=>{
    const found=document.querySelectorAll(selector);
    if(found.length!==1) throw Error("Ambiguous or absent target "+selector);
    return found[0];
  }));
  if(targets.size!==selectors.length) throw Error("Repeated contrast target");
  const cache=new WeakMap(), pairs={}, range=document.createRange();
  function rgb(value) {
    if(!/^rgb\(\d+, \d+, \d+\)$/.test(value)) throw Error("Unsupported colour "+value);
    return value.match(/\d+/g).map(Number);
  }
  function paint(e) {
    if(!e) return null;
    if(cache.has(e)) return cache.get(e);
    const s=getComputedStyle(e), inherited=paint(e.parentElement);
    if(s.opacity!=="1" || s.backgroundImage!=="none" || s.mixBlendMode!=="normal" ||
       s.filter!=="none" || s.backdropFilter!=="none" || s.textShadow!=="none" ||
       s.visibility!=="visible" || s.webkitTextFillColor!==s.color)
      throw Error("Unmodelled paint or hidden text at "+(e.id||e.className||e.localName));
    const bg=s.backgroundColor==="rgba(0, 0, 0, 0)" ? inherited?.bg : rgb(s.backgroundColor);
    const value={fg:rgb(s.color),bg};
    cache.set(e,value);
    return value;
  }
  function luminance(rgb) {
    const [r,g,b]=rgb.map(v=>v/255).map(c=>c<=.04045 ? c/12.92 : ((c+.055)/1.055)**2.4);
    return .2126*r+.7152*g+.0722*b;
  }
  function check(e) {
    const {fg,bg}=paint(e);
    if(!bg) throw Error("No opaque background");
    const key=fg.join(",")+" on "+bg.join(",");
    if(!pairs[key]) {
      const a=luminance(fg), b=luminance(bg);
      const ratio=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);
      if(ratio<4.5) throw Error("Low contrast "+key+" "+ratio);
      pairs[key]={ratio,samples:0};
    }
    pairs[key].samples++;
    for(let n=e;n && targets.size;n=n.parentElement) targets.delete(n);
  }
  let samples=0;
  const tables=document.querySelectorAll("#statute table");
  const other=[...targets].filter(e=>!e.closest("table"));
  for(const block of [...tables,...other]) {
    const table=block.closest("table");
    const wrapper=block.closest(".statute-table");
    const walker=document.createTreeWalker(block,NodeFilter.SHOW_TEXT);
    for(let t=walker.nextNode();t;t=walker.nextNode()) {
      const i=t.data.search(/\S/u);
      const e=t.parentElement;
      if(i<0 || e.closest("table")!==table) continue;
      // A long paragraph's centre may be under the contents panel or behind a
      // scroll edge. Bring a real text fragment into the lower visible area.
      range.setStart(t,i);
      range.setEnd(t,i+(t.data.codePointAt(i)>0xffff ? 2 : 1));
      let r=range.getBoundingClientRect();
      if(wrapper) {
        const box=wrapper.getBoundingClientRect();
        wrapper.scrollBy({left:r.x+r.width/2-(box.x+box.width/2),behavior:"instant"});
      }
      window.scrollBy({top:r.y+r.height/2-innerHeight*.8,behavior:"instant"});
      r=range.getBoundingClientRect();
      const hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
      if(!r.width || !r.height || hit!==e)
        throw Error("Unreachable text in "+(e.closest("td,th,table")?.id)+" "+t.data.slice(i,i+50)+
          " at "+[r.x,r.y]+" under "+(hit?.id||hit?.className||hit?.localName));
      check(e);
      samples++;
    }
  }
  if(targets.size) throw Error("Unchecked contrast targets "+[...targets].slice(0,2).map(e=>e.outerHTML.slice(0,120)));
  return {tables:tables.length,samples,pairs};
}

// Both Supply Acts have a two-tier heading, a department spanning four
// columns, numbered amounts and sometimes a full-width explanation. Test
// occupied slots directly, independently of axe's header inference.
function supplyGrid() {
  const headers=[], rowHeaders=[], cells=[];
  let rows=0, amounts=0, explicit=0;
  const text=c=>c.textContent.trim().replace(/\s+/g," ");
  const labels=["Estimate","Net resources authorised for current purposes",
    "Net resources authorised for capital purposes","Net Cash Requirement"];
  function association(c,expected) {
    const actual=c.headers.trim().split(/\s+/).map(id=>document.getElementById(id));
    if(actual.length!==expected.length || !expected.every(h=>actual.includes(h)))
      throw Error("Incorrect headers at "+c.id);
  }
  function record(c) {
    cells.push({id:c.id,text:text(c),explanation:c.colSpan===4});
  }
  const tables=document.querySelectorAll("#statute table");
  for(const t of tables) {
    function requireShape(ok) { if(!ok) throw Error("Unexpected Supply table "+t.id); }
    const [title,unit,department,...body]=Array.from(t.rows,r=>[...r.cells]);
    requireShape(t.tHead?.rows.length===2 && t.tBodies.length===1 && !t.tFoot);
    requireShape(title.length===4 && title.every((c,i)=>text(c)===labels[i] &&
      c.colSpan===1 && c.rowSpan===(i ? 1 : 2)));
    requireShape(unit.length===3 && unit.every(c=>text(c)==="(£)" && c.colSpan===1 && c.rowSpan===1));
    requireShape(department.length===1 && department[0].colSpan===4 &&
      department[0].rowSpan===1 && text(department[0]));
    for(const c of [...title,...unit,...department]) {
      requireShape(c.localName==="th");
      headers.push(text(c));
    }
    const linked=t.querySelector("[headers],th[scope=row]") || body.some(row=>row[0].localName==="th");
    if(linked) explicit++;
    const note=body.at(-1).length===1 ? body.pop()[0] : null;
    requireShape(text(body.at(-1)[0])==="Total" && body.at(-1).every(text));
    for(const row of body) {
      requireShape(row.length===4 && row.every(c=>c.colSpan===1 && c.rowSpan===1) && text(row[0]));
      if(linked) {
        requireShape(row[0].localName==="th" && row[0].scope==="row" && row[0].id);
        association(row[0],[title[0],department[0]]);
        rowHeaders.push(text(row[0]));
      } else {
        requireShape(row[0].localName==="td");
        record(row[0]);
      }
      for(let i=1;i<row.length;i++) {
        const c=row[i];
        requireShape(c.localName==="td");
        if(linked) association(c,[title[i],unit[i-1],department[0],row[0]]);
        record(c);
        if(text(c)) {
          requireShape(/^-?\d{1,3}(,\d{3})*$/.test(text(c)));
          amounts++;
        }
      }
      rows++;
    }
    if(note) {
      requireShape(note.localName==="td" && note.colSpan===4 && note.rowSpan===1);
      if(linked) association(note,[department[0]]);
      record(note);
    }
  }
  return {tables:tables.length,rows,amounts,headers,rowHeaders,cells,explicit};
}

async function checkSupply(page,name) {
  const {tables,rows,amounts,headers,rowHeaders,cells,explicit}=await page.evaluate(supplyGrid);
  assert.deepEqual([tables,rows,amounts,cells.length+rowHeaders.length],supply[name]);
  assert(!explicit || explicit===tables,"Partial Supply header associations");
  if(process.argv.includes("--linked")) assert.equal(explicit,tables,"Missing Supply header associations");
  if(!await page.evaluate(()=>Boolean(window.axe))) await page.evaluate(axe.source);
  const result=await page.evaluate(async()=>{
    const rules=["empty-table-header","scope-attr-valid","table-duplicate-name","table-fake-caption",
      "td-has-header","td-headers-attr","th-has-data-cells"];
    const r=await axe.run(document,{preload:false,runOnly:{type:"rule",values:rules}});
    const counts=items=>Object.fromEntries(items.map(item=>[item.id,item.nodes.length]));
    return {passed:counts(r.passes),failed:counts(r.violations),pending:counts(r.incomplete)};
  });
  assert.deepEqual(result.failed,{});
  const headingRule="th-has-data-cells", pending=result.pending[headingRule]||0;
  assert.deepEqual(result.pending,pending && !explicit ? {[headingRule]:pending} : {});
  assert.equal((result.passed[headingRule]||0)+pending,tables);
  const client=await page.context().newCDPSession(page);
  try {
    const {nodes}=await client.send("Accessibility.getFullAXTree");
    const roles=role=>nodes.filter(n=>!n.ignored && n.role.value===role);
    const nameOf=n=>n.name?.value?.trim().replace(/\s+/g," ")||"";
    assert.equal(roles("table").length,tables);
    assert.deepEqual(roles("columnheader").map(nameOf),headers);
    assert.deepEqual(roles("rowheader").map(nameOf),rowHeaders);
    const exposed=roles("cell"), shortNames=[];
    assert.equal(exposed.length,cells.length);
    // Chrome can shorten a multi-paragraph cell's computed name. Record
    // each such case. Require the text in the accessibility subtree as well.
    const tree=new Map(nodes.map(n=>[n.nodeId,n]));
    function content(n) {
      if(n.role.value==="StaticText") return nameOf(n);
      return (n.childIds||[]).map(id=>content(tree.get(id))).join("");
    }
    cells.forEach(({id,text,explanation},i)=>{
      const name=nameOf(exposed[i]);
      if(name===text) return;
      assert(explanation && name && text.startsWith(name),"Unexpected accessible name at "+id);
      assert.equal(content(exposed[i]).replace(/\s/g,""),text.replace(/\s/g,""),"Missing accessible text at "+id);
      shortNames.push({id,expected:text.length,exposed:name.length});
    });
    return {tables,rows,amounts,explicit,columnHeaders:headers.length,rowHeaders:rowHeaders.length,
      cells:cells.length,shortNames,tableRules:result};
  } finally { await client.detach(); }
}

(async()=>{
  const errors=[], pairs={}, views=[];
  const browser=await launch(engine);
  try {
    const page=await reader(browser,errors);
    for(const name of names) {
      await page.goto(pathToFileURL(path.join(root,name+".html")).href,{waitUntil:"load",timeout:35000});
      await page.evaluate(()=>{
        document.querySelectorAll("[data-item]").forEach(e=>{e.hidden=false;});
        document.querySelectorAll("details").forEach(e=>{e.open=true;});
      });
      for(const width of widths) {
        try {
          await page.setViewportSize({width,height:width<500 ? 846 : 980});
          await fontsReady(page);
          const cases=rule=>(previous.audit.needsReview[rule]||[]).filter(([n,w])=>n===name && w===width);
          const targets=cases("color-contrast").map(([,,n,selector])=>{
            assert.equal(n,1,"Only one selector was saved for multiple targets");
            assert.equal(selector.length,1);
            return selector[0];
          });
          const checked=await page.evaluate(inspect,targets);
          assert.equal(checked.tables,inventory[name+".html"].tables,"Table count differs from the archived reading");
          const view={name,width,tables:checked.tables,samples:checked.samples,reviewed:targets.length};
          if(supply[name]) view.supply=await checkSupply(page,name);
          for(const [,,count] of cases("th-has-data-cells")) {
            assert(view.supply && count<=view.supply.tables,"Unreviewed table headings");
          }
          for(const [key,{ratio,samples}] of Object.entries(checked.pairs)) {
            (pairs[key]||={ratio,samples:0}).samples+=samples;
          }
          views.push(view);
        } catch(e) {errors.push([name,width,e.message.slice(0,450)]);}
      }
    }
    if(views.length!==names.length*widths.length) errors.push(["incomplete scan"]);
    const states=new Set(views.filter(v=>v.supply).map(v=>Boolean(v.supply.explicit)));
    if(states.size>1) errors.push(["inconsistent Supply table editions"]);
    const sum=f=>views.reduce((n,v)=>n+v[f],0);
    const totals={views:views.length,tables:sum("tables"),samples:sum("samples"),reviewed:sum("reviewed")};
    report({engine,version:browser.version(),axe:axe.version,widths,pages:names.length,reviewSHA256:digest,totals,pairs,views,errors});
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
