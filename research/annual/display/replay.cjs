/* Replay whole documents from the archive. Every remote request is intercepted.
   No server or live connection is used. The optional screen bundle stays local. */
"use strict";
const assert=require("node:assert/strict"), fs=require("node:fs"), path=require("node:path");
const {createRequire}=require("node:module"), crypto=require("node:crypto"), zlib=require("node:zlib");
const test=createRequire(path.resolve(__dirname,"../../../tests/package.json")), pw=test("playwright");
const domain="https://www.legislation.gov.uk/";
const read=(name)=>JSON.parse(fs.readFileSync(path.join(__dirname,name)));
const digest=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
const load=name=>JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(__dirname,name))));
const plans=load("alignment.json.gz").documents;
const addresses=new Map(read("recovery.json").documents.map(r=>[r.key,r.targets.filter(x=>x.hits)]));
const checks=read("localise/results.json").rows;
for(const [key,items] of addresses){
  const other=checks.filter(r=>r.key===key);
  assert.equal(other.length,items.length);
  for(const r of items){
    const check=other.find(s=>s.ref===r.ref);
    assert(check && check.pointers===r.hits && r.number===check.number && check.title===r.title,key+" "+r.ref);
    r.selector=check.number_css;
  }
}
const options=process.argv.slice(2);
const engine=options.shift(), variant=options.shift(), mode=options.shift();
const bundle=process.env.LEXFOLD_STYLES;
const mobile=process.env.LEXFOLD_MOBILE==="1";
const viewport=mobile?{width:390,height:844}:{width:1360,height:920};
const cut=Number(process.env.LEXFOLD_LIMIT)||Infinity;
assert(["chrome","chromium","firefox","webkit"].includes(engine));
assert(["original","repair"].includes(variant));
assert(["screen","bare","styled"].includes(mode) && (mode==="bare" || bundle));
const target=process.env.LEXFOLD_RECORD;
const universe=process.env.LEXFOLD_FRAME||"diagnostic";
assert(["diagnostic","all","missing","sample","distinct","headings"].includes(universe));
const headings=universe==="headings"?load("headings.json.gz"):null;
if(headings)assert.equal(variant,"original");
function add(obj,k,n=1){obj[k]=(obj[k]||0)+n;}
function index(){
  const resources=new Map();
  for(const source of ["evidence","retry","../blocks/whole","../blocks/limits/evidence"]){
    for(const row of Object.values(read(source+"/manifest.json"))){
      if(!row.file?.endsWith(".html.gz"))continue;
      assert(!resources.has(row.url));
      resources.set(row.url,{...row,file:path.join(__dirname,source,row.file),type:"text/html"});
    }
  }
  if(mode!=="bare")for(const row of Object.values(read("resources.json"))){
    resources.set(row.url,{...row,file:path.join(bundle,row.file),
        type:row.url.endsWith(".css")?"text/css":"application/javascript"});
  }
  return resources;
}
function fetchLocal(asset){
  const data=zlib.gunzipSync(fs.readFileSync(asset.file));
  assert.equal(digest(data),asset.sha256,asset.file);
  return data;
}
function chosen(doc){
  const seen=new Set();
  return doc.rows.filter(r=>{
    if(headings)return Object.hasOwn(headings[doc.key],r.ref);
    const tag=universe==="sample"?Math.min(r.ids,3):r.ref;
    const fresh=!seen.has(tag); seen.add(tag);
    if(variant==="repair"||universe==="missing")return !r.ids;
    if(["distinct","sample"].includes(universe))return fresh;
    return universe==="all" || r.ids!==1 || r.index===1;
  }).slice(0,cut);
}
async function run(browser,assets,doc,rows,trace){
  const address=domain+doc.key;
  // Firefox rejects the navigation before Playwright can serve the archive
  // in offline mode. Its fallback proxy points to an unused local port.
  // The sole catch-all route below always fulfils from disk or aborts.
  const ctx=await browser.newContext({viewport,offline:engine!=="firefox",serviceWorkers:"block",javaScriptEnabled:mode==="screen",
    ...(engine==="firefox"?{proxy:{server:"http://127.0.0.1:1"}}:{})});
  const log={key:doc.key,activated:0,status:{},additional:{},scripts:[],load:null,examples:[],unusual:[]};
  if(headings)log.print={};
  const loaded=new Set();
  const response=assets.get(address);
  assert.equal(doc.page,response.sha256);
  const errors=[];
  await ctx.route("**/*",async route=>{
    const req=route.request(),url=req.url().split("#")[0],item=assets.get(url);
    if(!item || (item.type==="text/html" && url!==address) ||
       (item.type==="application/javascript" && mode!=="screen")){
      add(log.additional,req.resourceType());
      if(process.env.LEXFOLD_DEBUG && req.resourceType()!=="image")console.error("blocked",req.resourceType(),url.slice(0,220));
      return route.abort("blockedbyclient");
    }
    loaded.add(url);
    await route.fulfill({status:200,contentType:item.type+"; charset=utf-8",body:fetchLocal(item)});
  });
  try{
    const page=await ctx.newPage();
    page.on("pageerror",err=>{errors.push(err.message.slice(0,155));if(process.env.LEXFOLD_DEBUG)console.error(err.stack?.slice(0,300));});
    page.setDefaultTimeout(9000);
    await page.goto(address,{waitUntil:"load",timeout:45000});
    if(mode==="screen")await page.waitForTimeout(420);
    const bucket=await page.evaluateHandle(({fix,repair})=>{
      const s=document.querySelector("#viewLegSnippet");
      const links=Array.from(s.querySelectorAll('a[href^="#"]'));
      const visible=(s)=>s.innerText;
      const spans=s.querySelectorAll("span");
      const source=visible(s),oldLinks=links.map(x=>x.getAttribute("href"));
      const before=Array.from(document.querySelectorAll("[id]"),x=>[x,x.id]);
      for(const p of fix){
        const node=spans[p.span];
        if(!node||node.id||document.getElementById(p.ref)||node.className!==p.style ||
           document.querySelectorAll(p.selector).length!==1||document.querySelector(p.selector)!==node||
           node.textContent.replace(/\s+/g,"")!==p.display.replace(/\s+/g,""))throw Error("Ambiguous repair "+p.ref);
        if(repair)node.setAttribute("id",p.ref);
      }
      if(source!==visible(s)||links.some((n,i)=>n.getAttribute("href")!==oldLinks[i]) ||
         before.some(([n,id])=>n.id!==id))throw Error("Unexpected change to presentation");
      const ids=new Map();
      for(const elem of document.querySelectorAll("[id]")){
        if(!ids.has(elem.id))ids.set(elem.id,[]);
        ids.get(elem.id).push(elem);
      }
      return {links,ids,spans,source,altered:repair?fix.length:0};
    },{fix:addresses.get(doc.key),repair:variant==="repair"});
    const ready=await bucket.evaluate(({links,ids,altered})=>({
      altered,marks:links.map(x=>[x.getAttribute("href").slice(1),x.textContent.replace(/\s+/g,""),ids.get(x.getAttribute("href").slice(1))?.length||0])
    }));
    const refs=doc.rows.map(r=>[r.ref,r.extra==="“"?r.extra+r.label.replace(/\s+/g,""):r.label.replace(/\s+/g,"")+r.extra,
      r.ids||Number(variant==="repair")]);
    assert.equal(ready.marks.length,refs.length);
    for(const [i,row] of refs.entries())assert.deepEqual(ready.marks[i],row,doc.key+" #"+(i+1));
    log.load={links:refs.length,added:ready.altered,assets:loaded.size-1};
    for(const row of rows){
      const ref=row.ref;
      const anchor=(await bucket.evaluateHandle((b,i)=>b.links[i-1],row.index)).asElement();
      try{
        if(page.url().endsWith("#"+ref)){
          await page.evaluate(()=>location.replace("#lexfold-neutral"));
          await page.waitForURL(address+"#lexfold-neutral");
        }
        await anchor.evaluate(n=>n.scrollIntoView({behavior:"instant",block:"center"}));
        // A link that wraps in the desktop layout can have both ends
        // off-screen at 390 px. Centre a real line of print, not the
        // bounding rectangle, and check the hit before the native click.
        let point;
        if(mobile){
          point=await anchor.evaluate(n=>{
            const piece=()=>[...n.getClientRects()].sort((a,b)=>b.width-a.width)[0];
            const line=piece();
            window.scrollBy({left:line.x+line.width/2-innerWidth/2,behavior:"instant"});
            const r=piece(),x=Math.floor(r.x+r.width/2),y=Math.floor(r.y+r.height/2);
            if(!n.contains(document.elementFromPoint(x,y)))throw Error("No hit on the selected text");
            return {x,y};
          });
        }
        assert.notEqual(new URL(page.url()).hash,"#"+ref);
        await anchor.evaluate((n,observe)=>{
          n.__observed=[null,scrollX,scrollY];
          if(observe)n.addEventListener("click",ev=>n.__observed=[ev.isTrusted,scrollX,scrollY],{capture:true,once:true});
        },mode==="screen");
        if(process.env.LEXFOLD_DEBUG){
          console.error("source",await anchor.evaluate(n=>{
            window.addEventListener("click",e=>window.__lastEvent=e,{capture:true,once:true});
            return [n.outerHTML.slice(0,250),JSON.stringify(n.getBoundingClientRect()),scrollX,scrollY,innerWidth,innerHeight];
          }));
        }
        if(mobile)await page.mouse.click(point.x,point.y);
        else await anchor.click({timeout:4800});
        if(process.env.LEXFOLD_DEBUG)console.error("clicked",await anchor.evaluate(n=>[
          n.__observed,window.__lastEvent?.target?.outerHTML.slice(0,250),window.__lastEvent?.defaultPrevented,
          location.href,scrollX,scrollY,document.activeElement.outerHTML.slice(0,150)]));
        await page.waitForURL(address+"#"+ref,{timeout:3500});
        const outcome=await bucket.evaluate(({links,ids},i)=>{
          const element=links[i-1], click=element.__observed;
          const selector=location.hash.slice(1);
          const group=ids.get(selector)||[];
          const dest=document.querySelector(":target"),order=dest?group.indexOf(dest)+1:0;
          const box=dest?.getBoundingClientRect();
          const visible=!!box&&Math.floor(box.top)<innerHeight&&Math.ceil(box.bottom)>=0&&Math.floor(box.left)<innerWidth&&Math.ceil(box.right)>=0;
          return [click?.[0],selector,dest?.id||null,order,visible,Math.abs(scrollY-click?.[2])>1,
            dest?[dest.tagName,dest.className,Math.round(box.top),Math.round(box.bottom),Math.round(box.left),Math.round(box.right)]:null];
        },row.index);
        // With scripting off the page cannot run event handlers. Keep
        // requiring an actual change of URL and a new :target observation.
        if(mode==="screen")assert.equal(outcome[0],true,"Trusted activation missing");
        assert.equal(outcome[1],ref);
        const [, ,id,order,visible,moved]=outcome;
        const expect=row.ids||Number(variant==="repair");
        const correct=expect?id===ref&&order===1:!id;
        const effect=id===null?(moved?"absent-moved":"absent-still"):
          (order===1?(visible?"first-in-view":"first-outside"):"other");
        const kind=!row.ids?"missing":row.ids===1?"unique":row.ids===2?"nested":"several";
        add(log.status,kind+" "+effect);
        if(headings){
          const expected=headings[doc.key][ref];
          assert.equal(expected.copies,row.ids);
          const printed=await bucket.evaluate(({ids},{ref,title,tag})=>{
            const anchor=ids.get(ref)[0];
            if(document.querySelector(":target")!==anchor || !anchor.matches("a.LegAnchorID"))
              throw Error("Different target");
            let n=anchor.nextElementSibling;
            while(n && (!n.textContent.trim() || n.className.startsWith("LegArticleRef")))n=n.nextElementSibling;
            if(n?.localName!==tag || n.textContent.replace(/\s+/g," ").trim()!==title)
              throw Error("Different heading at "+ref+" "+n?.outerHTML.slice(0,160));
            const walker=document.createTreeWalker(n,NodeFilter.SHOW_TEXT);
            let first;
            while((first=walker.nextNode())&&!first.textContent.trim()){}
            if(!first)throw Error("Missing visible words");
            const start=first.textContent.search(/\S/);
            const word=document.createRange();
            word.setStart(first,start);
            word.setEnd(first,start+1);
            const r=word.getBoundingClientRect();
            const {left,top,width,height}=r;
            const x=left+width/2,y=top+height/2;
            return {left,top,width,height,inView:width>0 && height>0 && x>=0 && y>=0 && x<innerWidth && y<innerHeight,
              hit:n.contains(document.elementFromPoint(x,y))};
          },{ref,title:expected.title,tag:expected.tag});
          const effect=printed.inView?(printed.hit?"hit":"covered"):"outside";
          add(log.print,(visible?"marker in ":"marker out ")+effect);
          if(effect!=="hit")(log.printExceptions??=[]).push([row.index,ref,printed]);
        }
        trace.update([row.index,ref,id||"-",order].join("\t")+"\n");
        if(!correct || (expect&&!visible) || (!expect&&moved))log.unusual.push([row.index,...outcome.slice(1)]);
        if(!log.examples.some(r=>r[0]===kind))log.examples.push([kind,row.index,...outcome.slice(1)]);
        log.activated++;
      }catch(e){throw new Error(doc.key+" mark "+row.index+" to #"+ref+" "+e.message,{cause:e});}
      finally{await anchor.dispose();}
    }
    log.scripts=[...new Set(errors)];
    return log;
  }finally{await ctx.close();}
}
async function replay(browser,assets,doc,rows){
  const trace=crypto.createHash("sha256");
  // Using a fresh context also keeps repeated fragment changes from
  // exhausting a browsing session's navigation allowance.
  const limit=engine==="webkit"?96:Infinity;
  let result;
  for(let pos=0;pos<rows.length || pos===0;pos+=limit){
    const r=await run(browser,assets,doc,rows.slice(pos,pos+limit),trace);
    if(!result){result=r;continue;}
    assert.deepEqual(r.load,result.load);
    result.activated+=r.activated;
    for(const field of headings?["additional","status","print"]:["additional","status"]){
      for(const [k,v] of Object.entries(r[field]))add(result[field],k,v);
    }
    for(const e of r.examples)if(!result.examples.some(x=>x[0]===e[0]))result.examples.push(e);
    result.unusual.push(...r.unusual);
    if(r.printExceptions)(result.printExceptions??=[]).push(...r.printExceptions);
    result.scripts=[...new Set([...result.scripts,...r.scripts])];
  }
  result.trace=trace.digest("hex");
  return result;
}
async function main(){
  const assets=index();
  for(const item of assets.values())fetchLocal(item);
  const browser=engine==="chrome"?await pw.chromium.launch({channel:"chrome"}):await pw[engine].launch();
  const data={engine,version:browser.version(),playwright:test("playwright/package.json").version,
    platform:process.platform,arch:process.arch,viewport,mode,variant,universe,results:[]};
  if(target && process.env.LEXFOLD_RESUME==="1" && fs.existsSync(target)){
    const previous=JSON.parse(fs.readFileSync(target,"utf8"));
    assert.deepEqual({...previous,results:[]},data);
    data.results.push(...previous.results);
  }
  try{
    for(const doc of plans){
      if(options.length&&!options.includes(doc.key))continue;
      const rows=chosen(doc);
      if(!rows.length&&universe!=="all")continue;
      const done=data.results.find(row=>row.key===doc.key);
      if(done){
        assert.equal(done.activated,rows.length);
        continue;
      }
      const start=Date.now();
      const r=await replay(browser,assets,doc,rows);
      data.results.push(r);
      console.error(doc.key,(Date.now()-start)+"ms",JSON.stringify(r.status),r.activated,
        r.scripts.length+" script errors",r.unusual.length+" observations",r.load.assets+" assets");
      if(target){
        fs.writeFileSync(target+".part",JSON.stringify(data,null,2)+"\n");
        fs.renameSync(target+".part",target);
      }
    }
    assert(data.results.length);
    if(!target)console.log(JSON.stringify(data,null,2));
  }finally{await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
