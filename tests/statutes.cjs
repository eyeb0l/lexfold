/* Compare each rendered reading copy with the archived legislation, independently
   of the HTML writer. All requests are local. Use --no-js for the plain version. */
"use strict";
const {site,fs,path,launch,reader,visit,assert,report,selected}=require("./browser-kit.cjs");
const {gunzipSync}=require("node:zlib");
const {createHash}=require("node:crypto");
const engine=process.argv[2] || "chromium";
const scripting=!process.argv.includes("--no-js");
const click=process.argv.includes("--click");
const sha=bytes=>createHash("sha256").update(bytes).digest("hex");
const display=path.resolve(site,"../research/annual/display");
const documents=JSON.parse(gunzipSync(fs.readFileSync(path.join(display,"alignment.json.gz")))).documents;
const survey=JSON.parse(gunzipSync(fs.readFileSync(path.join(display,"outward/survey.json.gz"))));
const inventory=JSON.parse(fs.readFileSync(path.join(display,"fidelity/results.json"))).readings;
const samples=new Map();
for(const name of ["evidence","retry","../blocks/whole","../blocks/limits/evidence"]){
  const source=path.join(display,name);
  for(const r of Object.values(JSON.parse(fs.readFileSync(path.join(source,"manifest.json"))))){
    if(r.file?.endsWith(".html.gz"))samples.set(r.url,path.join(source,r.file));
  }
}

async function compare(page,doc,reading){
  const data=gunzipSync(fs.readFileSync(samples.get(reading.source)));
  assert.equal(sha(data),doc.page);
  const observed=await page.evaluate(raw=>{
    const xml=new DOMParser().parseFromString(raw,"application/xml");
    const original=xml.getElementById("viewLegSnippet")||xml.querySelector('[id="viewLegSnippet"]');
    if(!original)throw Error("Missing archived text");
    original.querySelector(".crest")?.remove();
    const target=document.getElementById("statute");
    const compact=text=>text.replace(/\s+/g,"");
    const space=text=>text.replace(/\s+/g," ").trim();
    const marks=Array.from(target.querySelectorAll('a[href^="#"]'));
    const stubs=new Map(),seen=new Set();
    for(const node of document.querySelectorAll("[id]")){
      if(seen.has(node.id)||!node.id)throw Error("Non-unique id "+node.id);
      seen.add(node.id);
    }
    const old=space(original.textContent),now=space(target.textContent);
    const said=compact(target.innerText);
    if(old!==now||compact(old)!==said) {
      const a=old===now?compact(old):old,b=old===now?said:now;
      let i=0;
      while(i<a.length&&a[i]===b[i])i++;
      throw Error([old===now?"Printed text":"Word spacing",i,a.slice(i-10,i+30),b.slice(i-10,i+30)].join(" / "));
    }
    const links=marks.map((a,i)=>{
      if(a.id!=="ref-"+(i+1) || !a.getClientRects().length)throw Error("Invisible link "+a.id);
      const id=a.hash.slice(1);
      if(!stubs.has(id)){
        const node=document.getElementById(id);
        if(!node || !target.contains(node) || !node.getClientRects().length)throw Error("Unreachable "+id);
        stubs.set(id,node);
      }
      if(a.hasAttribute("data-study") && !/^[a-z-]+\.html#[\w-]+$/.test(a.dataset.study))throw Error(a.dataset.study);
      return [id,compact(a.textContent),a.dataset.address||""];
    });
    const outward=Array.from(target.querySelectorAll('a[href]:not([href^="#"])')).filter(a=>!a.querySelector("img"))
      .map((a,i)=>{
        if(a.id!=="out-"+(i+1) || !a.dataset.from || !a.getClientRects().length)throw Error("Misplaced outward link "+a.id);
        if(a.dataset.reading==="outward"){
          if(!a.dataset.study || a.getAttribute("aria-describedby")!=="note-"+a.id ||
             !document.getElementById("note-"+a.id))throw Error("Missing warning "+a.id);
        }else if(a.matches("[data-reading],[data-study],[aria-describedby]"))throw Error("Unexpected warning "+a.id);
        return [a.href,space(a.textContent),a.dataset.study||""];
      });
    const headings=document.querySelectorAll(".outline-list a");
    let previous;
    for(const a of headings){
      const node=document.getElementById(a.hash.slice(1));
      if(!node || !target.contains(node) || (previous && !(previous.compareDocumentPosition(node)&4)))throw Error("Misplaced heading "+a.hash);
      previous=node;
    }
    for(const img of target.querySelectorAll("img")){
      if(img.naturalWidth===0 || !img.alt || !img.src.startsWith("file:"))throw Error("Missing local image");
    }
    const tables=target.querySelectorAll("table");
    return {characters:Array.from(said).length,headings:headings.length,links,outward,targets:stubs.size,
      tables:tables.length,images:target.querySelectorAll("img").length,lang:target.lang};
  },data.toString("utf8"));
  assert.equal(observed.lang,doc.key.endsWith("/welsh")?"cy":"en-GB");
  assert(observed.headings>1);
  assert.equal(observed.characters,reading.characters);
  assert.equal(observed.targets,reading.targets);
  assert.equal(observed.tables,reading.tables);
  assert.equal(observed.images,reading.formulae);
  assert.equal(observed.links.length,doc.rows.length);
  for(const [i,row] of doc.rows.entries()){
    const label=row.extra==="“"?row.extra+row.label:row.label+row.extra;
    assert.deepEqual(observed.links[i],[row.ref,label.replace(/\s+/g,""),row.ids===0?"restored":row.ids===1?"":"repeated"],
      doc.key+" occurrence "+(i+1));
  }
  const external=survey.find(d=>d.key===doc.key);
  assert.equal(external.page,doc.page);
  assert.equal(observed.outward.length,reading.external);
  assert.equal(observed.outward.length,external.rows.length);
  for(const [i,row] of external.rows.entries()){
    assert.equal(row.index,i+1);
    assert.deepEqual(observed.outward[i],[new URL(row.href,reading.source).href,row.shown??row.label,
      row.warning?"annotations.html#"+row.warning:""],doc.key+" outward "+(i+1));
  }
  return observed;
}

async function exercise(page,filename,rows) {
  let done=0;
  const seen=new Set();
  for(const r of rows){
    if(r.ids || seen.has(r.ref))continue;
    if(engine==="webkit" && done && done%80===0)await visit(page,filename);
    seen.add(r.ref);
    const mark=page.locator("#ref-"+r.index);
    await mark.evaluate(n=>n.scrollIntoView({block:"center",inline:"nearest"}));
    await mark.click({timeout:6000});
    assert.equal(new URL(page.url()).hash,"#"+r.ref);
    const result=await page.evaluate(()=>{
      const n=document.querySelector("#statute :target");
      if(!n)return null;
      const r=n.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;
      const hit=document.elementFromPoint(x,y);
      return [n.id,n.dataset.restored,n===hit||n.contains(hit)];
    });
    assert.deepEqual(result,[r.ref,r.number,true],filename+" click "+r.index+" "+JSON.stringify(result));
    // Chrome can fetch the page icon again on fragment navigation.
    // Let the browser finish painting before changing the URL again.
    if(engine==="chrome"){
      if(scripting)await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))));
      else await new Promise(done=>setTimeout(done,50));
    }
    done++;
  }
  return done;
}

(async()=>{
 const errors=[];
 const browser=await launch(engine);
 const results={engine,version:browser.version(),scripting,click,pages:0,characters:0,targets:0,marks:0,outward:0,warnings:0,images:0,tables:0,activated:0,errors};
 try{
   const use=Object.entries(inventory).filter(([name])=>selected.includes(name.slice(0,-5)));
   assert(use.length);
   const page=await reader(browser,errors,{javaScriptEnabled:scripting,viewport:{width:1190,height:854}});
   for(const [name,reading] of use){
     const doc=documents.find(d=>"https://www.legislation.gov.uk/"+d.key===reading.source);
     try{
       const key=name.slice(0,-5);
       await visit(page,key);
       const seen=await compare(page,doc,reading);
       for(const field of ["characters","targets","images","tables"])results[field]+=seen[field];
       results.marks+=seen.links.length;
       results.outward+=seen.outward.length;
       results.warnings+=seen.outward.filter(([, ,study])=>study).length;
       if(click)results.activated+=await exercise(page,key,doc.rows);
       results.pages++;
     }catch(e){errors.push([name,e.message.slice(0,360)]);}
   }
   if(use.length===73 && !errors.length) {
     assert.deepEqual([results.pages,results.characters,results.targets,results.marks,results.images,results.tables],
                      [73,6557667,9160,19976,6,315]);
     assert.deepEqual([results.outward,results.warnings],[6040,30]);
     if(click)assert.equal(results.activated,515);
   }
   report(results);
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
