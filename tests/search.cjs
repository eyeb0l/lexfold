/* Check ranking against the published registers rather than inferring
   the intended answer from the search entries themselves. No npm packages. */
"use strict";
const fs=require("node:fs");
const path=require("node:path");
const assert=require("node:assert/strict");
const root=path.resolve(__dirname,"..","site");
const search=require(path.join(root,"assets","lookup.js"));
const json=name=>JSON.parse(fs.readFileSync(path.join(root,"downloads",name+".json"),"utf8"));
const file=fs.readFileSync(path.join(root,"assets","search-index.js"),"utf8");
const prefix="window.lexfoldIndex = ";
assert(file.startsWith(prefix)&&file.endsWith(";\n"));
const rows=JSON.parse(file.slice(prefix.length,-2));
const index=search.prepare(rows);
const counts={},failures=[];
function check(group,query,expected,filter="") {
  const answer=search.find(index,search.query(query),filter);
  if(answer[0]?.doc.href!==expected)failures.push([group,query,expected,answer[0]?.doc.href]);
  counts[group]=(counts[group]||0)+1;
  return answer;
}
// Independently collect the primary entry, the paired reading (including
// earlier authorities it cites) and paragraph directions marked for review.
const cases=json("judgments").records;
const readings=json("whole-readings").records;
const reviewed=json("follow-review");
const directions=Object.entries(json("follow").rows)
  .filter(([id,row])=>["miss","other"].includes(row.reading[0]) || Object.hasOwn(reviewed,id));
assert.deepEqual([cases.length,readings.length,directions.length],[130,130,58]);
for(const {key,citation} of cases) {
  const href="decisions.html#uksc-"+key;
  const matches=check("citations",citation,href);
  const linked=readings.filter(r=>r.citation===citation ||
    [r.web.authority,r.paper.authority].some(text=>text?.match(/\[\d{4}\] UKSC \d+/g)?.includes(citation)));
  const expected=[href,...linked.map(r=>"readings.html#case-"+r.key),
    ...directions.filter(([id])=>id.startsWith(key.slice(2).replace("-",".")+"."))
      .map(([id])=>"directions.html#dir-"+id.replaceAll(".","-"))];
  assert.deepEqual(matches.filter(r=>r.doc.type==="Judgments").map(r=>r.doc.href).sort(),expected.sort(),citation);
  const [year,number]=key.split("-");
  check("reversed","UKSC "+year+" "+number,href);
}
for(const {id} of [...json("catalogue"),...json("drafts")])check("identifiers",id,id+".html");
for(const {id} of json("analysis").summary)check("instruments",id,"atlas-"+id.replaceAll("/","-")+".html");
for(const report of ["annual","primary"]) {
  for(const {act,series,language} of json(report).documents) {
    if(language!=="en")continue;
    check("primary",act,"pointers.html#act-"+series+"-"+act.split("/")[2]+"-en");
  }
}
const codes=new Set(),book=fs.readFileSync(path.join(root,"implementation.html"),"utf8");
for(const p of json("implementation").papers) {
  const paper=p.key.slice(0,2).toUpperCase()+" "+p.key.slice(2);
  for(const r of p.records) {
    const query=paper+" "+r.label;
    const anchor=p.key+"-"+r.code.toLowerCase().replace(/[^a-z0-9]+/g,"-");
    assert(book.includes('id="'+anchor+'"'),"No target "+anchor);
    const normal=search.normal(query);
    assert(!codes.has(normal),"Colliding change label "+query);
    codes.add(normal);
    check("changes",query,"implementation.html#"+anchor);
  }
}
for(const [topic,href] of [
    ["Land registration","boundary"],["Mental capacity","liberty"],["Case law","judgments"],
    ["surcharge","convictions"],["PL 15.1","immigration"],["Agnew","authority"],
    ["right to manage","management"],["Cresta Court","management"],["housing trust","bilingual"],["holiday pay","authority"],["FOI statistics","followup"],
    ["Cymraeg","paired"],["Brown v Ridley","boundary"],["Rome I","edges"]]) {
  check("topics",topic,href+".html");
}
check("topics","Deddf Llety Ymwelwyr","pointers.html#act-asc-5-cy");
assert.deepEqual(counts,{citations:130,reversed:130,identifiers:42,instruments:61,primary:68,changes:2293,topics:15});
for(const [term,href] of [
  ["CPR 6.26","CJ-D1.html#extract-1"],["CPR 6.5(3)","CJ-D1.html#extract-5"],
  ["Housing Act 2004 s 213","comparison.html#ukpga-2004-34-section-213"],
  ["HA 2004 s.213","HOU-D1.html#extract-2"],["TMA s59A","TX-D1.html#extract-4"],
  ["UK GDPR Art. 15","comparison.html#eur-2016-679-article-15"],
  ["EIR reg 11","DR-INF-01.html#extract-1"],["EIR 11","DR-INF-01.html#extract-1"],
  ["CRA 2015 s22","DR-CON-01.html#extract-1"],["method","method.html"],
  ["proofs","proofs.html"],["formalisation","proofs.html"],["overview","summary.html"]
])check("reader",term,href);
const tax=check("reader","payments on account","formal.html");
assert(tax.slice(0,5).some(m=>m.doc.href==="TX-01.html"));
assert(new Set(tax.slice(0,5).map(m=>m.doc.href.split("#")[0])).size===5);
assert(!search.accepts(search.normal("their environmental capacity"),search.query("EIR")));
assert(!search.accepts(search.normal("environmental capacity"),search.query("mental capacity")));
assert(!search.accepts(search.normal("section 213A"),search.query("s 213")));
assert.equal(search.find(index,search.query("[2025] UKSC 999")).length,0);
assert(!search.accepts(search.normal("APP HMAF70"),search.query("APP HMAF7")));
assert(!search.accepts(search.normal("Paul [2024] UKSC 11"),search.query("[2024] UKSC 1")));
assert(!search.accepts(search.normal("PL 15.11"),search.query("PL 15.1")));
assert(search.accepts(search.normal("30 March 2025 – Cymru"),search.query("2025 cymru")));
assert(search.accepts(search.normal("O’Donnell"),search.query("O'Donnell")));
assert(search.accepts(search.normal("£1,000"),search.query("1000")));
assert.equal(search.find(index,search.query(""),"Judgments").length,cases.length+readings.length+directions.length);
assert.equal(search.find(index,search.query(""),"Areas of law").length,22);
assert.equal(search.find(index,search.query(""),"Proposals").length,36);
assert.equal(search.find(index,search.query(""),"Unrecognised filter").length,0);
assert.equal(search.find(index,search.query("<script>not-a-result</script>")).length,0);
console.log(rows.length,"documents",counts);
if(failures.length) {
  console.error(failures.length,"rank failures",failures.slice(0,10));
  process.exitCode=1;
} else console.log("Every requested record ranked first.");
