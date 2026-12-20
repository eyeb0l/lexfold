/* Operate the actual static reader with the network disabled, including
   browser history, form events, narrative examples, and non-script fallbacks. */
"use strict";
const {site,fs,path,launch,reader,visit,assert,report}=require("./browser-kit.cjs");
const capacity=require("./capacity.cjs");
const engine=process.argv[2] || "chromium";
const load=name=>JSON.parse(fs.readFileSync(path.join(site,"downloads",name+".json"),"utf8"));
const visible=(page,list)=>page.locator("#"+list+">[data-item]:not([hidden])").count();
const tick=page=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r()))));
const contains=async(locator,s)=>assert((await locator.textContent()).includes(s),s+" missing from "+await locator.textContent());

// Chromium can request the file: favicon after the document has loaded, even
// on a same-document URL change. Let it finish before the next navigation.
async function checkMark(page) {
  await page.waitForLoadState("networkidle");
  assert(await page.locator(".brand img").evaluateAll(images=>images.length>0 &&
    images.every(i=>i.complete && i.naturalWidth>0 && i.currentSrc.endsWith("/mark.svg"))));
}

async function sharedAddresses(page) {
  const sample=load("retrieval");
  await visit(page,"shared#section-207-4");
  const rendered=await page.locator('#marks>details').evaluateAll(nodes=>Object.fromEntries(nodes.map(n=>[
    n.id,Array.from(n.querySelectorAll('blockquote'),b=>Array.from(b.querySelectorAll(".passage-line"),
      t=>t.textContent.replace(/\s+/g," ").trim()))
  ])));
  const expected=Object.fromEntries([...sample.inner,...sample.outer].map(entry=>[
    entry.original[0].id.toLowerCase().replaceAll(".","-"),
    entry.original.map(p=>{
      let mark="";
      return p.lines.flatMap(item=>{
        if("mark" in item) { mark="("+item.mark+") "; return []; }
        const row=mark+item.words;
        mark="";
        return [row];
      });
    })
  ]));
  assert.deepEqual(rendered,expected);
  assert.equal(Object.values(rendered).flat().length,48);
  await contains(page.locator("#section-207-4[open] blockquote").last(),"electronic whereabouts");
  await visit(page,"shared?motion=one#checks");
  assert.equal(await visible(page,"marks"),11);
  await page.locator("select[name=motion]").selectOption("six");
  assert.equal(await visible(page,"marks"),1);
  await page.locator("#rule-65-11-2-b summary").click();
  const path=(await page.locator("#rule-65-11-2-b .route-steps").textContent()).split(" → ");
  assert.equal(path.length,7);
  assert.equal(path.at(-1),path[0]);
  await visit(page,"shared?group=outer#checks");
  assert.equal(await visible(page,"marks"),5);
  await page.locator("select[name=label]").selectOption("different");
  assert.equal(await visible(page,"marks"),1);
  await page.locator("#rule-2-1-5-2 summary").click();
  await contains(page.locator("#rule-2-1-5-2 blockquote").last(),"Election petitions");
  await visit(page,"shared#schedule-1-paragraph-272-b");
  await contains(page.locator("#schedule-1-paragraph-272-b[open] blockquote").last(),"sections 749");
  await visit(page,"service");
  await page.locator('a[href="shared.html#rule-73-3-8"]').first().click();
  await page.waitForLoadState("load");
  await contains(page.locator("#rule-73-3-8[open] blockquote").last(),"permission");
}

async function allowanceLists(page) {
  const data=load("section-675");
  await visit(page,"allowances#two-lists");
  const sheet=page.locator("#two-lists");
  const panel=sheet.locator(".received:visible"), radios=sheet.locator("input[type=radio]");
  assert.equal(await radios.count(),3);
  assert(await radios.nth(1).isChecked());
  const views=["substitution","returned","directed_example"];
  for(const i of [1,2,0,1]) {
    if(!await radios.nth(i).isChecked()) await radios.nth(i).locator("..").click();
    assert.equal(await panel.count(),1);
    assert.equal(await panel.locator(".misplaced").count(),i===1?1:0);
    assert.deepEqual(await panel.locator("dd").allTextContents(),[
      ["Section 2","Sections 3 and 1(2B)","Article 3(4)"],
      ["Article 4","Articles 5 and 3(2B)","Article 3(4)"],
      ["Section 2","Sections 3 and 1(2B)","Article 4","Articles 5 and 3(2B)"],
    ][i]);
    if(!await panel.locator("details").evaluate(e=>e.open)) await panel.locator("summary").click();
    const expected=["1","2"].flatMap(n=>[
      "("+n+") "+data.stems[n],...data.lists[views[i]][n].slice(1,-1).map(k=>data.definitions[k])
    ]);
    assert.deepEqual(await panel.locator("blockquote:visible p").allTextContents(),expected);
  }
  await page.emulateMedia({media:"print"});
  assert.equal(await panel.count(),3);
  assert.equal(await sheet.locator("fieldset:visible").count(),0);
  await page.emulateMedia({media:"screen"});
}

async function definitionRecords(page) {
  await allowanceLists(page);
  for(const kind of ["contribution","income"]) {
    const id="term-"+kind+"-based-jobseeker-s-allowance";
    await visit(page,"terms#"+id);
    const row=page.locator("#"+id+"[open]");
    await contains(row.locator(".reading-note"),"Northern Ireland");
    await row.locator('a[href="atlas-ukpga-2003-1.html#p-section-675"]').click();
    await page.waitForURL(/atlas-ukpga-2003-1\.html#p-section-675$/);
    const section=page.locator("#p-section-675:visible");
    await contains(section.locator(".reading-note"),"The Rule names (2)");
    assert.equal(await section.locator('a[href^="lists.html#"]').count(),2);
    await section.locator('a[href^="lists.html#"]').first().click();
    await page.waitForURL(/lists\.html#ukpga-2003-1-section-675-1$/);
    await contains(page.locator("#ukpga-2003-1-section-675-1[open]"),"Article 4");
  }
  assert.equal(await page.locator("#marks>details").count(),158);
  assert.equal(await page.locator("#marks .new-list ~ .list-words").count(),542);
  assert.equal(await page.locator("#marks>[data-opening=exact]").count(),45);
  assert.equal(await page.locator('#marks>[data-act="ukpga-2003-1"]').count(),113);
  const data=load("detached");
  assert.equal(data.counts.outside,158);
  await visit(page,"lists?group=earlier_list#locations");
  assert.equal(await visible(page,"marks"),5);
  const car=page.locator("#ukpga-1988-52-section-185-1-c");
  await car.locator("summary").click();
  await contains(car.locator(".list-words").first(),"2540 kilograms");
  await contains(car.locator(".list-words").nth(1),"motor cycle");
  await visit(page,"lists#ukpga-2010-15-schedule-3-paragraph-30D-5");
  const additions=page.locator('#marks>details[open] .reading-note');
  assert.equal(await additions.count(),2);
  for(const addition of await additions.all()) await contains(addition,"E+W only");
  await visit(page,"atlas-ukpga-2003-1");
  await page.locator('#provisions [name=status]').selectOption("notes");
  assert.equal(await visible(page,"addresses"),7);
  await page.locator('#p-section-116 a[href="insertions.html"]').click();
  await page.waitForURL(/insertions\.html$/);
  await contains(page.locator("main"),"automatic car or van for a disabled employee");
}

async function twoDepartures(page) {
  const changes=load("substitutions").substitution;
  await visit(page,"verbs#the-three-lines");
  const lines=page.locator("#the-three-lines blockquote");
  assert.deepEqual(await lines.allTextContents(),[changes.before,changes.expected,changes.returned]);
  assert.equal(await lines.first().locator("del").textContent(),changes.removed);
  assert.equal(await lines.last().locator("mark").textContent(),"do");
  const figures=load("calendars").figures;
  for (const [name,anchor,rows] of [["departure","one-night",figures.dates],["balance","two-endpoints",figures.releases]]) {
    await visit(page,name+"#"+anchor);
    const sheet=page.locator("#"+anchor), panel=sheet.locator(".received:visible");
    const radio=sheet.locator("input[type=radio]");
    assert.equal(await radio.count(),3);
    assert(await radio.nth(1).isChecked());
    for(const i of [1,2,0,1]) {
      const row=rows[i];
      if(!await radio.nth(i).isChecked()) await radio.nth(i).locator("..").click();
      assert.equal(await panel.count(),1);
      assert(await radio.nth(i).isChecked());
      if(name==="departure") {
        await contains(panel.locator(".receipt-label"),row.prison.slice(-2)+" June. Leaves the UK on "+row.country.slice(-2));
        assert.deepEqual(await panel.locator("dd").allTextContents(),[row.earlier,row.later].map(x=>x?"Yes":"No"));
        if(i===1) await contains(panel.locator(".test-conclusion"),"Neither");
      } else {
        assert.deepEqual(await panel.locator("td").allTextContents(),[...row.capped,...row.deferred].map(n=>"Day "+n));
        assert.equal(await panel.locator("td.differs").count(),i*2);
        await contains(panel.locator(".receipt-label"),row.delay+" whole days");
      }
      if(i===1) {
        await radio.nth(i).focus();
        await radio.nth(i).press("ArrowRight");
        assert(await radio.nth(2).isChecked());
      }
    }
    await page.emulateMedia({media:"print"});
    assert.equal(await panel.count(),3);
    assert.equal(await sheet.locator("fieldset:visible").count(),0);
    await page.emulateMedia({media:"screen"});
    assert.equal(await panel.count(),1);
  }
}

async function sharedLetter(page) {
  await visit(page,"twin#which-words");
  const sheet=page.locator("#which-words"), choice=sheet.locator("input[value=part]");
  const lines=sheet.locator(".received:visible .received-line");
  assert.equal(await lines.count(),1);
  await contains(lines.first(),"British subject");
  await contains(sheet.locator(".receipt-link:visible"),"back to (b)");
  await choice.focus();
  await choice.press("ArrowRight");
  assert(await sheet.locator("input[value=all]").isChecked());
  assert.deepEqual(await lines.locator("span:first-child").allTextContents(),["(a)","(b)","(b)"]);
  await contains(lines.last(),"Gibraltar");
  assert((await sheet.locator(".received:visible a").getAttribute("href")).endsWith("/25/2A/2025-01-01/data.xml"));
  await sheet.getByText("Paragraph (b)",{exact:true}).first().click();
  assert(await choice.isChecked());
  assert.equal(await lines.count(),1);
  assert((await sheet.locator(".received:visible a").getAttribute("href")).endsWith("/25/2A/b/2025-01-01/data.xml"));
  await page.emulateMedia({media:"print"});
  assert.equal(await lines.count(),4);
  assert.equal(await sheet.locator("fieldset:visible").count(),0);
  await page.emulateMedia({media:"screen"});
}

async function filmWindow(page) {
  const data=load("film-cases"),box=page.locator("#conversion-exercise");
  await visit(page,"conversion?answers=bad#try-the-twelve-checks");
  const focus=box.locator(".film-focus");
  const title=box.locator("#film-title"), clear=box.locator("[data-clear]");
  await contains(title,"file A");
  const answer=v=>box.locator('[data-reply="'+v+'"]');
  const questions=new Set();
  for (const [id,path] of Object.entries(data.adaptive.paths)) {
    for (let i=0;i<path.length;i++) {
      const prefix=path.slice(0,i);
      questions.add(prefix);
      const ref=data.adaptive.steps[prefix];
      const visible=box.locator("[data-film]:visible");
      const dates=await visible.locator("time").evaluateAll(ls=>ls.map(x=>x.dateTime));
      assert.deepEqual(dates,Object.values(data.experiment.cases[ref.example].events).sort());
      assert.equal(data.experiment.cases[ref.example].passes[Number(id)-1],path[i]==="Y");
      await contains(box.locator("#film-progress"),ref.candidates.length+" checks left");
      await answer(path[i]).focus();
      await page.keyboard.press(i%2===0?"Enter":"Space");
      assert(await focus.evaluate(n=>n===document.activeElement));
      assert.equal(new URL(page.url()).searchParams.get("answers"),path.slice(0,i+1));
    }
    await contains(title,"fit check "+id);
    assert.equal(await box.locator("[data-rule]:visible").getAttribute("data-rule"),id);
    assert(await box.locator('[data-result="'+id+'"]').evaluate(n=>n.classList.contains("selected")));
    assert.equal(await box.locator("[data-reply]:visible").count(),0);
    await box.locator("[data-back]").click();
    assert.equal(new URL(page.url()).searchParams.get("answers"),path.slice(0,-1));
    await clear.click();
    assert.equal(new URL(page.url()).searchParams.has("answers"),false);
    assert(await clear.isDisabled());
  }
  assert.equal(questions.size,11);
  await visit(page,"conversion?answers=YNYY#try-the-twelve-checks");
  await contains(title,"fit check 1");
  await contains(box.locator(".film-record"),"A yes · B no · C yes · D yes");
  await page.reload();
  await contains(box.locator("[data-rule]:visible"),"our reading");
  await box.locator(".film-files summary").click();
  assert.equal(await box.locator("[data-result]:visible").count(),12);
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  return {rules:12,questions:questions.size};
}

async function proofLibrary(page) {
  const studies=load("proof-index");
  const expected=studies.flatMap(s=>s.claims);
  assert.deepEqual([studies.length,expected.length],[34,374]);
  await visit(page,"proof-library");
  const input=page.locator("#proof-query");
  const status=page.locator(".proof-lookup [role=status]");
  const visibleRows=page.locator(".proof-study:not([hidden]) li:not([hidden])");
  await contains(status,"374 results in 34 studies");
  const published=await page.locator(".proof-set li").evaluateAll(rows=>rows.map(row=>({
    anchor:row.id,
    name:row.querySelector("strong").textContent,
    statement:row.querySelector("p").textContent,
    formal:row.querySelector("code").textContent,
    line:Number(row.querySelector(".line-id").firstChild.textContent.split(" ")[1]),
  })));
  assert.deepEqual(published,expected);
  const unmatched=await page.evaluate(names=>{
    const input=document.querySelector("#proof-query");
    const missing=[];
    for(const [name,key] of names) {
      input.value=name;
      input.dispatchEvent(new Event("input",{bubbles:true}));
      const row=document.getElementById(key);
      if(!row || row.closest("[hidden]") || !row.closest("details").open ||
         document.querySelectorAll(".proof-study:not([hidden]) li:not([hidden])").length!==1)missing.push(name);
    }
    return missing;
  },expected.map(c=>[c.name,c.anchor]));
  assert.deepEqual(unmatched,[]);
  await input.fill("Lexfold.Review.bothEqualities");
  await contains(status,"1 result in 1 study");
  assert.equal(await visibleRows.count(),1);
  await visibleRows.locator("summary").click();
  assert(await visibleRows.locator("code").isVisible());
  await page.reload();
  assert.equal(await input.inputValue(),"Lexfold.Review.bothEqualities");
  assert.equal(await visibleRows.count(),1);
  await visibleRows.locator(".line-id").click();
  await tick(page);
  assert(await visibleRows.locator("code").isVisible());
  await input.fill("zzzyyyxxx");
  await contains(status,"No results.");
  assert.equal(await visibleRows.count(),0);
  await page.locator('.contents a[href="#reading-legislation"]').click();
  await tick(page);
  assert.equal(await input.inputValue(),"");
  assert.equal(await visibleRows.count(),expected.length);
  await input.fill("Review.lean");
  assert.equal(await page.locator(".proof-study:not([hidden])").count(),1);
  await page.locator('.proof-lookup button[type="reset"]').click();
  assert(await input.evaluate(el=>el===document.activeElement));
  for(const file of ["Timing.lean","Certificate.lean","Timeline.lean","Place.lean","Review.lean"]) {
    const study=studies.find(s=>s.file===file);
    const item=study.claims.at(-1);
    await visit(page,"proof-library?q=missingword#"+item.anchor);
    await tick(page);
    assert(await page.locator("#"+item.anchor+" code").isVisible());
    assert.equal(await input.inputValue(),"");
    assert(await page.locator("#"+item.anchor).evaluate(e=>{
      const rect=e.getBoundingClientRect();
      return rect.bottom>0 && rect.top>=0 && rect.top<innerHeight/2;
    }),item.anchor+" must be on screen");
    await checkMark(page);
  }
  await visit(page,"proof-library?q=Agnew");
  await page.locator('.proof-help a[href="#lexfold-review-bothequalities"]').click();
  await tick(page);
  assert(await page.locator("#lexfold-review-bothequalities code").isVisible());
  return {studies:studies.length,statements:published.length,allNamesFound:true};
}

async function certificates(page) {
  await page.setViewportSize({width:320,height:740});
  await visit(page,"certificates#change-the-dates");
  const calendar=page.locator("#change-the-dates");
  const result=calendar.locator(".expiry-result:visible");
  assert.equal(await result.getAttribute("data-option"),"30-20");
  for(const [start,filed,title,outcome] of [
    ["30","19","Before Royal Assent","No"],["31","19","Before Royal Assent","No"],
    ["31","20","Ordinary new rule","No"],["30","20","Transitional rule","Yes, for now"]
  ]) {
    for(const [name,value] of [["begin",start],["claim",filed]]) {
      await calendar.locator('label:has(input[name='+name+'][value="'+value+'"])').click();
    }
    assert.equal(await result.getAttribute("data-option"),start+"-"+filed);
    assert.equal(await result.locator(".filing-verdict").textContent(),outcome);
    await contains(calendar.locator("[role=status]"),title);
    await contains(calendar.locator("[data-filing-day]"),filed+" Mar 2025");
    assert.equal(new URL(page.url()).searchParams.get("dates"),start+"-"+filed);
  }
  const select=page.locator("#other-certificates select");
  const detail=page.locator("#other-certificates .certificate-case:visible");
  const cases=load("certificate-dates");
  assert.equal(cases.length,18);
  for(const row of cases) {
    await select.selectOption(row.id);
    assert.equal(await detail.getAttribute("data-option"),row.id);
    const answer={met:"Condition met in the example",failed:"This route fails",open:"Still subject to completion"};
    assert.equal(await detail.locator(".filing-verdict").textContent(),answer[row.expect.result]);
    await contains(detail.locator(".filing-why"),row.note);
    await contains(detail.locator("dl"),row.expect.provisional?"Initially passes":"Fails");
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  }
  await visit(page,"certificates?dates=31-19&example=direction#other-certificates");
  assert.equal(await result.getAttribute("data-option"),"31-19");
  assert.equal(await detail.getAttribute("data-option"),"direction");
  await calendar.locator("input[name=claim]:checked").focus();
  await page.keyboard.press("ArrowRight");
  assert.equal(await result.getAttribute("data-option"),"31-20");
  assert.equal(new URL(page.url()).searchParams.get("example"),"direction");
  await checkMark(page);

  await visit(page,"filing#five-checks");
  const sheet=page.locator("#five-checks"), status=sheet.locator("[role=status]");
  const trial=load("filing-dates");
  const rules=sheet.locator("tbody tr");
  const expected=["110","000","010","111","011"];
  assert.deepEqual(expected,trial[0].passes.map((_,i)=>trial.slice(0,3).map(r=>r.passes[i]?"1":"0").join("")));
  assert.deepEqual(await rules.evaluateAll(rs=>rs.map(r=>r.dataset.answers)),expected);
  for(let i=0;i<27;i++) {
    const states=i.toString(3).padStart(3,"0").replaceAll("2","-");
    for(const [n,value] of [...states].entries()) {
      await sheet.locator("fieldset").nth(n).locator('label:has(input[value="'+value+'"])').click();
    }
    const fits=expected.filter(key=>[...states].every((c,k)=>c==="-"||key[k]===c));
    const live=sheet.locator("tbody tr.fits");
    assert.deepEqual(await live.evaluateAll(rows=>rows.map(row=>row.dataset.answers)),states==="---"?[]:fits);
    await contains(status,fits.length===0?"No check fits":fits.length===1?"One check fits":fits.length+" checks");
    assert.equal(new URL(page.url()).searchParams.get("answers"),states==="---"?null:states);
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  }
  await checkMark(page);
  await visit(page,"filing?answers=110#five-checks");
  await contains(status,"Last day or filing");
  await sheet.getByRole("button",{name:"Reset"}).click();
  await contains(status,"5 checks are possible.");
  assert(!new URL(page.url()).searchParams.has("answers"));
  await sheet.locator(".filing-dates summary").click();
  assert.equal(await sheet.locator(".filing-dates h3:visible").count(),6);
  return {expiry:4,histories:cases.length,answers:27,filings:trial.length};
}

async function expenditure(page) {
  const amounts = row => row.locator(".tax-answer td").allTextContents();
  await page.setViewportSize({width:320,height:754});
  await visit(page,"switch#worked-amounts");
  const select=page.locator("[name=history]"), body=page.locator(".tax-item:visible");
  for (const [name,before,after] of [
    ["company-b","Unknown","£700,000"], ["hidden","£400,000","£400,000"],
    ["common-input","£540,000","£540,000"], ["reversal","£130,000","£240,000"],
    ["negative","−£200,000","£150,000"], ["larger-uk","£450,000","£350,000"]
  ]) {
    await select.selectOption(name);
    assert.equal(await body.getAttribute("data-value"),name);
    assert.deepEqual(await amounts(body),[before,after]);
    assert(await body.locator(".tax-answer").isVisible());
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    if (name==="negative") await contains(body.locator("tbody tr:last-child"),"Unresolved");
  }
  await visit(page,"switch?history=negative#worked-amounts");
  assert.equal(await select.inputValue(),"negative");
  await body.locator(".tax-extra summary").click();
  await contains(body.locator(".tax-extra p"),"−£300,000");
  await visit(page,"totals#range-of-answers");
  const known=page.locator(".tax-control input");
  assert.deepEqual(await amounts(body),["£600,000","£800,000"]);
  const lowerBounds=[200,400,300,400,600,600,700,700];
  for(const [i,low] of lowerBounds.entries()) {
    const key=i.toString(2).padStart(3,"0");
    for(let i=0;i<3;i++) await known.nth(i).setChecked(key[i]==="1");
    assert.equal(await body.getAttribute("data-value"),key);
    assert.equal(new URL(page.url()).searchParams.get("known"),key);
    assert.deepEqual(await amounts(body),low===700?["£700,000"]:["£"+low+",000","£800,000"]);
    const entries=await body.locator("tbody tr").evaluateAll(rows=>rows.map(tr=>
      [...tr.querySelectorAll("td")].map(td=>Number(td.textContent.replace(/[^0-9]/g,"")))));
    const [eu,old,now,result]=entries;
    for(let i=0;i<result.length;i++) {
      assert.equal(old[i]+now[i],1200000);
      assert.equal(Math.min(eu[i]+now[i],1600000)-800000,result[i]);
      assert(key[0]!=="1" || now[i]===600000);
      assert(key[1]!=="1" || eu[i]===900000);
      assert(key[2]!=="1" || old[i]<=eu[i]);
    }
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  }
  await visit(page,"totals?known=010#range-of-answers");
  assert.deepEqual(await amounts(body),["£300,000","£800,000"]);
  return {histories:6,combinations:8};
}

async function sourceNotes(page) {
  const notes=load("source-readings");
  const initial=notes.filter(item=>item.selection==="original");
  assert.equal(initial.length,52);
  assert.equal(notes.filter(item=>item.earlier).length,3);
  await visit(page,"sources");
  await page.getByRole("link",{name:notes.length+" follow-ups"}).click();
  await page.waitForURL("**/sources.html?reading=any");
  const field=page.locator('[name="reading"]');
  assert.equal(await field.inputValue(),"any");
  assert.equal(await page.locator("#sources>li[data-reading]").count(),notes.length);
  assert.equal(await page.locator("#sources .reading-note").count(),notes.length);
  assert.equal(await page.locator("#sources h2").filter({hasText:"Just a moment"}).count(),0);
  const actual=await page.locator("#sources>li[data-reading]").evaluateAll(items=>items.map(item=>({
    url:item.querySelector('h2 a').getAttribute('href'),
    judgement:item.querySelector('.reading-note > p').textContent,
    sources:Array.from(item.querySelectorAll('.reading-note > ul a'),a=>a.getAttribute("href")),
    earlier:item.querySelector('.reading-note details > p')?.textContent||""
  })).sort((x,y)=>x.url<y.url?-1:1));
  assert.deepEqual(actual,notes.map(item=>({url:item.url,judgement:item.judgement,
    sources:item.evidence.map(e=>e.url),earlier:item.earlier?.judgement||""})));
  for(const outcome of new Set(notes.map(item=>item.outcome))) {
    await field.selectOption(outcome);
    assert.equal(await page.locator("#sources>li:is(:not([hidden]),[data-other-page])").count(),
                 notes.filter(r=>r.outcome===outcome).length);
  }
  await field.selectOption("same-print");
  await page.locator('[name="check"]').selectOption("Direct request failed");
  const visibleOne=page.locator("#sources>li:not([hidden])");
  await visibleOne.locator(".reading-note > summary").click();
  await contains(visibleOne.locator(".reading-note > p"),"101 and 102");
  await visibleOne.locator(".reading-note details > summary").click();
  await contains(visibleOne.locator(".reading-note details > p"),"not independently located");
  await page.reload();
  assert.equal(await visible(page,"sources"),1);
  assert.equal(await field.inputValue(),"same-print");
  await page.locator('[data-filter="sources"] [type="reset"]').click();
  await tick(page);
  assert.equal(await visible(page,"sources"),30);
  const retries=load("pdf-retries");
  await page.getByRole("link",{name:"52 PDF page references still to check"}).click();
  await page.waitForURL("**/sources.html?reading=pdf");
  assert.equal(await field.inputValue(),"pdf");
  const outstanding=page.locator("#sources [data-pdf-check]");
  const alerts=await outstanding.evaluateAll(rows=>rows.map(item=>({
    url:item.dataset.pdfCheck, text:item.textContent, title:item.querySelector("strong").textContent,
    covered:item.closest("[data-item]").dataset.reading.split("|").includes("pdf"),
    link:item.querySelector("a")?.getAttribute("href") || null
  })));
  assert.equal(alerts.length,38);
  assert.equal(retries.documents.length,alerts.length);
  for(const doc of retries.documents){
    const mark=alerts.find(x=>x.url===doc.url);
    assert(mark?.covered && mark.text.includes("15 December 2026"),doc.url);
    assert.equal(mark.title,"PDF "+(doc.wanted.length===1?"page ":"pages ")+doc.wanted.join(", "));
    const host=new URL(doc.url).hostname;
    assert.equal(mark.link,host==="eur-lex.europa.eu"?"twentyfive.html":
      host==="www.find-tender.service.gov.uk"?"corrections.html":null);
    if(doc.url===retries.bill.url.split("#")[0])assert(mark.text.includes(retries.bill.finding));
  }
  assert.equal(await page.locator("#sources>li:not([hidden]):not(:has([data-pdf-check]))").count(),0);
  assert.equal(await visible(page,"sources"),30);
  await page.getByRole("button",{name:"Next",exact:true}).first().click();
  assert.equal(await visible(page,"sources"),7);
  await checkMark(page);
  await page.reload();
  assert.equal(await visible(page,"sources"),7);
  await checkMark(page);
  return {readings:notes.length,earlier:3,uncheckedPDFs:alerts.length};
}

async function navigation(page) {
  await visit(page,"index");
  // With macOS keyboard navigation at its default, WebKit uses Option-Tab
  // to include links in its traversal. The skip link should still come first.
  await page.keyboard.press(engine==="webkit" && process.platform==="darwin" ? "Alt+Tab" : "Tab");
  assert.equal(await page.evaluate(()=>document.activeElement.className),"skip");
  await page.keyboard.press("Enter");
  await page.waitForFunction(()=>document.activeElement.id==="main");
  const opener=page.locator(".search-link");
  await opener.focus();
  await page.keyboard.press("Enter");
  const search=page.locator("#quick-search input");
  assert(await search.evaluate(e=>e===document.activeElement));
  await search.fill("APP HMAF7");
  await page.waitForFunction(()=>document.querySelector('#quick-search a[href="implementation.html#hc217-missing"]'));
  await page.keyboard.press("ArrowDown");
  assert(await page.evaluate(()=>document.activeElement.matches("#quick-search .results a")));
  await page.keyboard.press("ArrowUp");
  assert(await search.evaluate(e=>e===document.activeElement));
  await page.keyboard.press("Escape");
  if(await page.locator("#quick-search").isVisible()) await page.keyboard.press("Escape");
  await page.waitForFunction(()=>!document.querySelector("#quick-search").open);
  assert(await opener.evaluate(e=>document.activeElement===e));
  await page.keyboard.press("Control+k");
  assert(await page.locator("#quick-search").isVisible());
  await page.locator("#quick-search [data-close]").click();
  await page.setViewportSize({width:390,height:844});
  await page.locator(".menu-toggle").click();
  assert(await page.evaluate(()=>document.activeElement===document.querySelector("#main-nav a")));
  await page.keyboard.press("Escape");
  assert(await page.evaluate(()=>document.activeElement===document.querySelector(".menu-toggle")&&document.getElementById("main-nav").hidden));
  await page.setViewportSize({width:1280,height:900});
  await page.waitForFunction(()=>!document.getElementById("main-nav").hidden);
}

async function searchIndex(page) {
  await visit(page,"search?q=REP-01");
  const input=page.locator(".full-search [name=q]");
  await page.waitForFunction(()=>document.querySelector('.results a[href="REP-01.html"]'));
  await input.fill("Deddf Llety Ymwelwyr");
  await page.waitForFunction(()=>document.querySelector('.results a[href="pointers.html#act-asc-5-cy"]'));
  for(const [term,href] of [
    ["[2024] UKSC 29","decisions.html#uksc-2024-29"],
    ["Mental capacity","liberty.html"],
    ["PL 15.1","immigration.html"],
    ["HC 217 APP HMAF7","implementation.html#hc217-apphmaf7"]
  ]) {
    await input.fill(term);
    await page.waitForFunction(href=>document.querySelector(".results>a")?.getAttribute("href")===href,href);
  }
  await page.locator(".results>a").first().click();
  const specific=page.locator("#hc217-apphmaf7");
  await specific.waitFor({state:"visible"});
  await tick(page);
  assert(await specific.evaluate(el=>el.closest("details").open && el.getBoundingClientRect().top<innerHeight));
  await page.goBack();
  await page.waitForFunction(()=>document.querySelector(".full-search [name=q]")?.value==="HC 217 APP HMAF7");
  await input.fill("reform");
  const next=page.locator(".more-results");
  await next.waitFor({state:"visible"});
  assert.equal(await page.locator(".results>a").count(),20);
  await next.click();
  assert((await page.locator(".results>a").count())>20);
  assert(await page.evaluate(()=>document.activeElement===document.querySelectorAll(".results>a")[20]));
  await input.fill("ZZZXQ <script>invalid</script>");
  await page.waitForFunction(()=>document.querySelector(".search-status").textContent.includes("No matches"));
  assert.equal(await page.locator(".results a").count(),0);
  await input.fill("x".repeat(251));
  await page.waitForFunction(()=>document.querySelector(".search-status").textContent.includes("250 characters"));
  await page.locator(".search-controls button").click();
  await page.waitForFunction(()=>!document.getElementById("directory").hidden);
  assert(await input.evaluate(x=>x.value===""&&x===document.activeElement));
  return page.evaluate(()=>window.lexfoldIndex.length);
}

async function filters(page) {
  await visit(page,"catalogue");
  const choices=page.locator('[data-filter="catalogue"]');
  assert.equal(await visible(page,"catalogue"),35);
  for(const [state,n] of [["narrow",18],["replace",1],["retain",15],["pause",1]]) {
    await choices.locator("select[name=decision]").selectOption(state);
    assert.equal(await visible(page,"catalogue"),n);
  }
  assert.equal(await page.locator("#catalogue article:not([hidden]) a.row").getAttribute("href"),"REP-01.html");
  await choices.locator("input[name=q]").fill("Impossible search zzzz");
  await contains(choices.locator("[role=status]"),"No matches");
  await choices.locator("button[type=reset]").click();
  await tick(page);
  assert.equal(await visible(page,"catalogue"),35);
  assert(await choices.locator("[name=q]").evaluate(e=>e===document.activeElement));
  await choices.locator("select[name=scope]").selectOption("England");
  assert.equal(await visible(page,"catalogue"),7);
  await visit(page,"roadmap#task-PLN-01");
  assert(await page.locator("#task-PLN-01").isVisible());
  await page.locator("#task-PLN-01 a.more").click();
  await contains(page.locator("#priority"),"Bassetlaw");
  for(const [term,id] of [["EIR","public-access-to-information"],["mental capacity","mental-capacity-and-care"],
                         ["holding deposit","housing-and-residential-tenancies"]]) {
    await visit(page,"areas?q="+encodeURIComponent(term));
    assert.equal(await visible(page,"areas"),1,term);
    assert(await page.locator('#areas a[href="area-'+id+'.html"]').isVisible());
  }
  await visit(page,"pointers?findings-test=pair&texts-coverage=none#inventory");
  assert.equal(await visible(page,"findings"),11);
  assert.equal(await visible(page,"texts"),16);
  await contains(page.locator("[data-filter=texts] [role=status]"),"23");
  await page.locator("#inventory .page-links").first().getByText("Next").click();
  assert.equal(await visible(page,"texts"),7);
  assert(await page.evaluate(()=>document.activeElement===document.querySelector("#texts details:not([hidden])>summary")));
  const url=new URL(page.url());
  assert.equal(url.searchParams.get("texts-page"),"2");
  assert.equal(url.searchParams.get("findings-test"),"pair");
  await page.reload();
  await checkMark(page);
  assert.equal(await visible(page,"texts"),7);
  await visit(page,"pointers?findings-later=plain#checks");
  assert.equal(await visible(page,"findings"),10);
  await visit(page,"implementation?trigger=missing#instructions");
  assert.equal(await visible(page,"directions"),3);
  assert.equal(await page.locator("#directions details:not([hidden]) .instruction-pages li").count(),9);
  assert.equal(await page.locator("#directions .instruction-pages li sup").count(),1308);
  await visit(page,"implementation?trigger=certificate#instructions");
  assert.equal(await visible(page,"directions"),6);
  await visit(page,"implementation?paper=hc836&q=PL5#instructions");
  assert.equal(await visible(page,"directions"),1);
  assert(await page.locator("#hc836-5").isVisible());
  await visit(page,"decisions?reading=split#readings");
  assert.equal(await visible(page,"judgments"),2);
  for(const [fragment,count] of [["reading=miss",16],["year=2025&reading=miss",6],
    ["term=none&page=all",63],["year=2025&term=none&page=all",28]]) {
    await visit(page,"decisions?"+fragment+"#readings");
    assert.equal(await visible(page,"judgments"),count);
  }
  await visit(page,"areas?q=six+good+leads");
  assert(await page.locator('#areas a[href="opening.html"]').isVisible());
  await visit(page,"areas?q=right+to+manage");
  assert(await page.locator('#areas a[href="HOU-02.html"]').isVisible());
  await visit(page,"areas?q=adverse+possession");
  assert(await page.locator('#areas a[href="area-land-registration-and-possession.html"]').isVisible());
  await page.locator('#areas a[href="area-land-registration-and-possession.html"]').click();
  await page.locator('#studies a[href="boundary.html"]').click();
  assert(await page.locator("#cottage").isVisible());
  await visit(page,"authorities?role=direct#register");
  assert.equal(await visible(page,"case-laws"),7);
  await visit(page,"terms?page=99999");
  assert.equal(await visible(page,"terms"),25);
  await page.locator(".page-links").first().getByText("Show all",{exact:false}).click();
  assert(await page.locator("#terms>[data-item]").count()>25);
  assert.equal(await visible(page,"terms"),await page.locator("#terms>[data-item]").count());
}

async function fragments(page) {
  const probes=[
    ["authorities","uksc-2025-6-ukpga-1981-61"],
    ["decisions?year=2025","uksc-2024-1"],
    ["decisions","uksc-2026-16"],
    ["pointers?findings-test=label","ukpga-26-1763"],
    ["pointers","act-asc-5-cy"],
    ["pointers","act-ukcm-4-en"],
    ["implementation?trigger=clock","hc584-missing"],
    ["implementation","hc590-appia2"],
    ["implementation","edition-pl"]
  ];
  for(const [f,id] of probes) {
    await visit(page,f+"#"+id);
    await tick(page);
    const result=await page.evaluate(id=>{
      const el=document.getElementById(id);
      if(!el) return "missing";
      const r=el.getBoundingClientRect();
      return [el.closest("details").open,!!el.offsetWidth,r.bottom>0&&r.top<innerHeight];
    },id);
    assert.deepEqual(result,[true,true,true],f+"#"+id+" "+JSON.stringify(result));
  }
  await visit(page,"pointers#asp-4-10");
  await page.locator('#asp-4-10 a[href="#act-asp-4-en"]').click();
  await page.waitForFunction(()=>document.getElementById("act-asp-4-en").open);
  await page.locator('#act-asp-4-en a[href="#asp-4-176"]').click();
  await page.waitForFunction(()=>document.getElementById("asp-4-176").open);
  await page.goBack();
  await tick(page);
  assert(await page.locator("#act-asp-4-en").isVisible());
  await visit(page,"decisions#%EA");
  assert.equal(await visible(page,"judgments"),25);
  return probes.length;
}

async function safeguards(page) {
  const observed=load("safeguards");
  await visit(page,"safeguards#scope-of-the-reference");
  const figure=page.locator("#scope-of-the-reference");
  const visibleChoice=figure.locator("[data-choice]:visible");
  assert.equal(await visibleChoice.count(),1);
  await contains(visibleChoice,"no literal target");
  for (const [choice,number,words] of [["one",15,"15 sections"],["both",28,"13 additional"],["exact",0,"no literal target"]]) {
    await figure.locator('[value="'+choice+'"]').check();
    assert.equal(await visibleChoice.getAttribute("data-choice"),choice);
    await contains(visibleChoice,words);
    const bars=await figure.locator(".nine-track i").evaluateAll(list=>list.map(e=>getComputedStyle(e).backgroundColor));
    assert.equal(bars.length,28);
    assert.equal(bars.filter(v=>v!=="rgba(0, 0, 0, 0)"&&v!=="transparent").length,number);
  }
  for (const i of [1,2]) {
    const chapter=figure.locator("#look-at-chapter-"+i);
    await chapter.locator("summary").click();
    const links=chapter.locator("li a");
    const rows=await links.evaluateAll(as=>as.map(a=>[a.hash.slice(1),a.querySelectorAll("span")[1].textContent]));
    const ids=observed.part9["part-9-chapter-"+i];
    assert.deepEqual(rows,ids.map(id=>[id,observed.titles[id]]));
    assert(await links.last().isVisible());
    await chapter.locator("summary").click();
  }
  await page.emulateMedia({media:"print"});
  assert.equal(await visibleChoice.count(),3);
  await page.emulateMedia({media:"screen"});
}

async function depositRoutes(page) {
  const example=load("deposit-dates");
  await visit(page,example.proposal);
  const head=page.locator(".page-head");
  await contains(head,"Since 1 April 2023");
  await contains(head,"28 January 2025");
  await contains(head,"4 February 2025");
  for (const key of ["article","information","order","amendment"]) {
    assert.equal(await head.locator('a[href="'+example.sources[key]+'"]').count(),1);
  }
  const go=head.locator('a[href="comparison.html#'+example.comparison+'"]');
  await go.focus();
  await page.keyboard.press("Enter");
  await page.waitForURL("**/comparison.html#"+example.comparison);
  const row=page.locator("#"+example.comparison);
  if(!await row.evaluate(e=>e.open)) await row.locator("summary").click();
  await contains(row,"14 to 28 days");
  await contains(row,"28 to 35 days");
  for (const key of ["before","after","article","later"]) {
    assert.equal(await row.locator('a[href="'+example.sources[key]+'"]').count(),1);
  }
  await row.locator('a[href="'+example.proposal+'.html#deposit-dates"]').click();
  await page.waitForURL("**/"+example.proposal+".html#deposit-dates");
  assert(await page.locator("#deposit-dates").isVisible());
}

async function unpaired(page) {
  await depositRoutes(page);
  const expected=load("versions").records;
  await visit(page,"comparison?status=unresolved#evidence");
  assert.equal(await visible(page,"comparison"),4);
  assert.deepEqual((await page.locator('#comparison>[data-item]:visible').evaluateAll(els=>els.map(e=>e.id))).sort(),
                   Object.keys(expected).sort());
  for(const [key,r] of Object.entries(expected)) {
    await visit(page,"comparison#"+key);
    const row=page.locator("#"+key);
    assert(await row.evaluate(el=>el.open));
    await contains(row,r.follow_up.conclusion);
    await contains(row,r.follow_up.limit);
    const target="unpaired.html#"+r.follow_up.link;
    await row.locator('a[href="'+target+'"]').click();
    await page.waitForURL("**/"+target);
    assert(await page.locator("h2#"+r.follow_up.link).isVisible());
  }
}

async function scheduleRoute(page) {
  await visit(page,"blocks#two-schedules");
  const figure=page.locator("#two-schedules");
  await contains(figure.locator("#schedule-guide"),"Northern Ireland");
  for (const [anchor,territory] of [["schedule-2-paragraph-2-7-d","Northern Ireland"],
                                    ["schedule-1-paragraph-7-d","Great Britain"]]) {
    const route=figure.locator('a[href="act-ukpga-22.html#'+anchor+'"]');
    await contains(route,territory);
    await route.focus();
    await page.keyboard.press("Enter");
    await page.waitForURL("**/act-ukpga-22.html#"+anchor);
    assert(await page.locator("#"+anchor).isVisible());
    await page.goBack();
    await page.waitForURL("**/blocks.html#two-schedules");
    assert(await figure.isVisible());
  }
}

async function schedules(page) {
  const data=load("quotations").rows;
  const byId=new Map(data.map(r=>[r.code,r]));
  await scheduleRoute(page);
  for (const date of ["enacted","2026-12-01"]) {
    await page.locator('input[value="'+date+'"]').check();
    for (const frame of ["whole","part"]) {
      await page.locator('input[value="'+frame+'"]').check();
      const journey=page.locator(".journey:visible");
      assert.equal(await journey.count(),1);
      assert.equal(await journey.getAttribute("data-day"),date);
      assert.equal(await journey.getAttribute("data-view"),frame);
      for (const [i,k] of ["600eaff7","329550f8"].entries()) {
        const obs=byId.get(k).views[date][frame];
        assert.equal(await journey.locator(".journey-start a").nth(i).getAttribute("href"),obs.source);
        const target=journey.locator(".journey-end").nth(i);
        if (obs.status==="linked") assert.equal(await target.locator("a").getAttribute("href"),new URL(obs.href,obs.source).href);
        else {
          await contains(target,"Plain text");
          assert.equal(await target.locator("a").count(),0);
        }
      }
    }
  }
  await page.emulateMedia({media:"print"});
  assert.equal(await page.locator(".journey:visible").count(),4);
  await page.emulateMedia({media:"screen"});
  await page.locator('a[href="quotations.html?pair=exact#checks"]').first().click();
  const form=page.locator("[data-filter=marks]");
  await form.locator("[role=status]").filter({hasText:"62 matching"}).waitFor();
  await contains(form.locator("[role=status]"),"62 matching");
  const all=await page.locator("#marks>details").evaluateAll(xs=>xs.map(el=>({
    id:el.id.slice(5),quote:el.querySelector("blockquote").textContent,
    number:el.querySelector("mark").textContent,
    other:el.querySelector(".pair-note a")?.getAttribute("href").slice(6)
  })));
  assert.equal(all.length,140);
  const pairs=load("quotation-pairs").pairs;
  for(const r of all){
    const row=byId.get(r.id);
    assert.equal(r.quote,row.line.replace("⟦","").replace("⟧",""));
    assert.equal(r.number,row.label);
    const pair=pairs.find(x=>x.agree===r.id || x.disagree===r.id);
    assert.equal(r.other,pair?.agree===r.id?pair.disagree:pair?.agree);
  }
  await form.locator("[name=act]").selectOption("ukpga-2025-22");
  assert.equal(await visible(page,"marks"),2);
  await form.locator("[name=result]").selectOption("disputed");
  assert.equal(await visible(page,"marks"),1);
  await page.locator("#mark-329550f8 summary").click();
  await page.locator("#mark-329550f8 .pair-note a").click();
  await tick(page);
  assert(await page.locator("#mark-600eaff7 blockquote").isVisible());
  await contains(form.locator("[role=status]"),"140 total");
  for (const [result,n] of [["across",4],["disputed",59],["stays",77]]) {
    await visit(page,"quotations?result="+result+"#checks");
    await contains(form.locator("[role=status]"),n+" matching");
  }
  return {marks:all.length,pairs:pairs.length,views:4};
}

async function addresses(page) {
  await visit(page,"addresses#three-links");
  for (const [order,id] of [[16,"p00232"],[17,"p00245"],[15,"p00166"]]) {
    await page.locator('.address-demo label:has(input[value="'+order+'"])').click();
    const result=page.locator(".address-result:visible");
    assert.equal(await result.count(),1);
    assert.equal(await result.getAttribute("data-mark"),String(order));
    await contains(result,order===15?"No match":"One match");
    assert.equal(await result.locator("a").last().getAttribute("href"),"act-ukpga-32.html#"+id);
  }
  await page.emulateMedia({media:"print"});
  assert.equal(await page.locator(".address-result:visible").count(),3);
  await page.emulateMedia({media:"screen"});
}

async function readingDesk(page) {
  await addresses(page);
  const hash=async value=>{
    await page.waitForFunction(value=>location.hash==="#"+value,value);
    await tick(page);
    await page.locator("#"+value).waitFor({state:"attached"});
  };
  const front=async selector=>{
    const result=await page.locator(selector).evaluate(a=>{
      // A multi-line link's bounding box includes the gap between lines.
      // Test a point on every painted fragment, including the short last one.
      const runs=Array.from(a.getClientRects()).filter(r=>r.width && r.height);
      if(!runs.length)return [a.id,"no visible text"];
      for(const {top,left,width,height} of runs){
        const found=document.elementFromPoint(left+width/2,top+height/2);
        if(!a.contains(found))return [a.id,top,found?.tagName,found?.className];
      }
      return "visible";
    });
    assert.equal(result,"visible");
  };
  const choice=page.locator(".journey-back");
  const guide=page.locator("#journey");
  await page.locator(".address-result:visible a").first().click();
  await hash("ref-15");
  await contains(guide,"Restored");
  assert.equal(await choice.getAttribute("href"),"#p00166");
  await choice.click();
  await hash("p00166");
  await front("#p00166");
  assert.equal(await choice.getAttribute("href"),"#ref-15");
  await choice.click();
  await hash("ref-15");
  await front("#ref-15");
  await page.locator("#journey button").click();
  assert(await guide.isHidden());
  assert.equal(await page.evaluate(()=>document.activeElement.id),"ref-15");
  const tabs=page.locator("#references");
  await tabs.locator("summary").click();
  await tabs.locator("select").selectOption("restored");
  const find=tabs.locator("input");
  await find.fill("link 15");
  await contains(tabs.locator("[role=status]"),"1 reference.");
  assert.equal(await tabs.locator("mark").textContent(),"2");
  await tabs.locator(".link-listing a").click();
  await hash("ref-15");
  assert(await guide.isVisible());
  await page.locator("#outline summary").click();
  const filter=page.locator("#outline input");
  await filter.fill("Seizure and detention");
  assert.equal(await page.locator(".outline-list a:visible").count(),1);
  await filter.fill("notintheact");
  await contains(page.locator("#outline [role=status]"),"No heading found");
  await filter.press("Escape");
  assert(!await page.locator("#outline").evaluate(e=>e.open));
  await visit(page,"acts");
  const books=page.locator("[data-filter=books]");
  await books.locator('[name="links"]').selectOption("warning");
  assert.equal(await visible(page,"books"),8);
  await books.locator('[name="links"]').selectOption("external");
  assert.equal(await visible(page,"books"),53);
  await books.locator('[name="links"]').selectOption("");
  await books.locator('[name="language"]').selectOption("cy");
  assert.equal(await visible(page,"books"),5);
  const welsh=page.locator("#books [data-item]:visible h3 a").first();
  await welsh.click();
  assert.equal(await page.locator("#statute").getAttribute("lang"),"cy");
  assert.equal(await page.locator('#statute a[id^="ref-"]').count(),0);
  assert.equal(await page.locator('#statute a[id^="out-"]').count(),46);
  await tabs.locator("summary").click();
  assert.deepEqual(await tabs.locator("option").allTextContents(),["Outward links (46)"]);
  await find.fill("Ddeddf Rheoleiddio ac Arolygu Gofal Cymdeithasol");
  await contains(tabs.locator('a[href="#out-1"] mark'),"Rheoleiddio");
  await contains(tabs.locator('a[href="#out-1"] b'),"section 1(2)");
  await page.locator('.act-head a[lang="en"]').click();
  assert.equal(await page.locator("#statute").getAttribute("lang"),"en-GB");
  await checkMark(page);
  await visit(page,"annotations?group=quotes#checks");
  const checks=page.locator("[data-filter=marks]");
  await contains(checks.locator("[role=status]"),"69 matching");
  await checks.locator('[name="group"]').selectOption("primary");
  await checks.locator('[name="result"]').selectOption("local");
  assert.equal(await visible(page,"marks"),4);
  await page.locator("#quote-asp-13-461 summary").click();
  await page.locator('#quote-asp-13-461 a[href$="#ref-461"]').click();
  await hash("ref-461");
  await contains(guide,"this quotation");
  await page.locator(".journey-study").click();
  await hash("quote-asp-13-461");
  assert(await page.locator("#quote-asp-13-461").evaluate(e=>e.open));
  await visit(page,"annotations?group=local#checks");
  await contains(checks.locator("[role=status]"),"13 matching");
  await checks.locator('[name="group"]').selectOption("scope");
  assert.equal(await visible(page,"marks"),9);
  await page.locator("#scope-ukpga-18-1108 summary").click();
  await page.locator('#scope-ukpga-18-1108 a[href$="#ref-1108"]').click();
  await hash("ref-1108");
  await page.locator(".journey-study").click();
  await hash("scope-ukpga-18-1108");
  // Outward 53 and 63 have the same label and URL. Only the first has a warning.
  const published="https://www.legislation.gov.uk/ukpga/2009/4/section/1179FC";
  await visit(page,"act-ukpga-8#out-63");
  await contains(guide,"Outward 63 · section 27(8)");
  await contains(guide,"online");
  assert.equal(await choice.getAttribute("href"),published);
  assert.equal(await guide.locator(".journey-alt[href],.journey-study[href]").count(),0);
  await tabs.locator("summary").click();
  await tabs.locator("select").selectOption("external");
  await contains(tabs.locator("[role=status]"),"1,211 references");
  await find.fill(published);
  assert.equal(await tabs.locator(".link-listing a").count(),17);
  await find.fill("out-53");
  await tabs.locator(".link-listing a").click();
  await hash("out-53");
  await contains(guide,"1179DJ");
  await find.fill("#out-63");
  await tabs.locator(".link-listing a").click();
  await hash("out-63");
  await contains(guide,"Outward 63 · section 27(8)");
  assert.equal(await guide.locator(".journey-alt[href],.journey-study[href]").count(),0);
  assert(await guide.locator(".journey-alt").isHidden() && await guide.locator(".journey-study").isHidden());
  // Observe the reader's click handling, then stop the browser before it goes online.
  const native=await page.locator("#out-63").evaluate(a=>{
    let result;
    document.addEventListener("click",e=>{
      result=[e.defaultPrevented,e.target.closest("a").href];
      e.preventDefault();
    },{once:true});
    a.click();
    return result;
  });
  assert.deepEqual(native,[false,published]);
  await tabs.locator("select").selectOption("outward");
  assert.equal(await tabs.locator(".link-listing a").count(),0);
  await find.fill("");
  assert.equal(await tabs.locator(".link-listing a").count(),8);
  await tabs.locator(".link-listing a").first().click();
  await hash("out-53");
  await contains(guide,"1179DJ");
  assert.equal(await choice.getAttribute("href"),"https://www.legislation.gov.uk/ukpga/2009/4/section/1179FC");
  await page.locator(".journey-study").click();
  await hash("out-ukpga-8-53");
  await contains(page.locator("#out-ukpga-8-53"),"1179DJ");
  const warnings=load("outward");
  assert.equal(warnings.length,30);
  const files=new Map();
  for(const r of warnings) {
    const [series,,chapter]=r.key.split("/");
    const file="act-"+series+"-"+chapter;
    if (!files.has(file)) files.set(file,[]);
    files.get(file).push(r);
  }
  const before=page.viewportSize();
  await page.setViewportSize({width:390,height:844});
  for (const [file,notes] of files) {
    await visit(page,file);
    const marked=page.locator('#statute a[data-reading="outward"]');
    assert.deepEqual(await marked.evaluateAll(nodes=>nodes.map(a=>a.id)),notes.map(r=>"out-"+r.index));
    assert.equal(await page.locator('#statute [id^="out-"]').count(),
                 await page.locator('#statute a[href^="https://"]').count());
    for (const r of notes) {
      const id="out-"+r.index;
      const mark=page.locator("#"+id);
      await mark.evaluate(e=>e.scrollIntoView({block:"center"}));
      await mark.click();
      await hash(id);
      await contains(guide,r.reason);
      assert.equal(await choice.getAttribute("href"),new URL(r.href,r.source).href);
      assert.equal(await page.locator(".journey-alt").getAttribute("href"),r.suggested);
      assert.equal(await page.locator(".journey-study").getAttribute("href"),"annotations.html#"+r.code);
      await front("#"+id);
      await guide.locator("button").click();
      assert.equal(await page.evaluate(()=>document.activeElement.id),id);
    }
    await checkMark(page);
  }
  await visit(page,"act-ukpga-32");
  await tabs.locator("summary").click();
  await tabs.locator("input").fill("link 15");
  await tabs.locator(".link-listing a").click();
  await hash("ref-15");
  assert(!await tabs.evaluate(t=>t.open));
  await front("#ref-15");
  await page.locator("#ref-15").click();
  await hash("p00166");
  await front("#p00166");
  await choice.click();
  await hash("ref-15");
  await front("#ref-15");
  await page.setViewportSize(before);
  return {warnings:warnings.length,files:files.size};
}

async function hearingDates(page) {
  const source=load("chronology");
  const added=source.pairs.filter(p=>p.cited>p.end && p.cited<p.handed);
  assert.deepEqual([added.length,new Set(added.map(p=>p.source)).size,new Set(added.map(p=>p.target)).size],[29,22,25]);
  const repeats=added.map(p=>added.filter(q=>p.target===q.target).length);
  assert.equal(Math.max(...repeats),2);
  assert.equal(repeats.filter(n=>n===2).length,8);
  await visit(page,"hearing-dates");
  const slider=page.locator("#file-day");
  const result=page.locator("#date-result");
  const jump=page.locator('[data-day="next"]');
  await contains(result,"1 of 3 delivered by 2 July 2024");
  await jump.click();
  await contains(result,"2 of 3 delivered by 12 September 2024");
  await page.locator('[data-day="week"]').click();
  await contains(result,"3 of 3 delivered by 13 November 2024");
  await slider.focus();
  await page.keyboard.press("ArrowLeft");
  await contains(result,"2 of 3 delivered by 12 November 2024");
  assert.equal(await slider.getAttribute("aria-valuetext"),"12 November 2024");
  await checkMark(page);
  await page.reload();
  await contains(result,"2 of 3 delivered by 12 November 2024");
  await checkMark(page);
  await page.locator("#case-picker").selectOption("2026-4");
  await contains(result,"3 of 3 delivered by 10 December 2025");
  await contains(page.locator("[data-day-note]"),"order is unknown");
  await page.locator("#cited-list a").last().click();
  await page.waitForFunction(()=>document.getElementById("pair-2026-4-2025-44").open);
  await visit(page,"hearing-dates?feature=split#citations");
  assert.equal(await visible(page,"judgment-pairs"),12);
  await page.locator("#pair-2026-25-2025-3>summary").click();
  await contains(page.locator("#pair-2026-25-2025-3"),"Lord Leggatt · dissenting");
  await page.locator('#pair-2026-25-2025-3 a[href="decisions.html#uksc-2025-3"]').click();
  await page.waitForFunction(()=>document.getElementById("uksc-2025-3").open);
  await page.locator('#uksc-2025-3 a[href="hearing-dates.html#pair-2026-25-2025-3"]').click();
  await page.waitForFunction(()=>document.getElementById("pair-2026-25-2025-3").open);
  await visit(page,"hearing-dates?case=bad&day=-8&timing=unheard#citations");
  assert.equal(await visible(page,"judgment-pairs"),6);
  assert.equal(await slider.inputValue(),"0");
  assert.equal(await page.locator("#case-picker").inputValue(),"2024-41");
  const audit=await page.evaluate(pairs=>{
    // The assertions use ISO dates and the property of each link rather than
    // a count computed by the control under test. Exercise every day, including DST.
    const choice=document.getElementById("case-picker");
    const input=document.getElementById("file-day");
    const formatter=new Intl.DateTimeFormat("en-GB",{dateStyle:"long",timeZone:"UTC"});
    const days=iso=>Date.parse(iso)/86400000;
    const readings=[...new Set(pairs.map(r=>r.source))];
    let checked=0;
    if(choice.options.length!==readings.length) throw Error("Lost citing judgment");
    for(const key of readings) {
      choice.value=key;
      choice.dispatchEvent(new Event("change",{bubbles:true}));
      const group=pairs.filter(r=>r.source===key).sort((a,b)=>a.cited.localeCompare(b.cited));
      const from=days(group[0].end), to=days(group[0].handed);
      if(!group.length || input.value!=="0" || Number(input.max)!==to-from) throw Error("Misplaced dates "+key);
      for(let current=from;current<=to;current++) {
        const value=new Date(current*86400000);
        const here=value.toISOString().slice(0,10);
        input.value=current-from;
        input.dispatchEvent(new Event("input",{bubbles:true}));
        const expected=group.filter(p=>p.cited<=here).length;
        const report=expected+" of "+group.length+" delivered by "+formatter.format(value);
        if(document.getElementById("date-result").textContent!==report) throw Error("Wrong day "+key+" "+here);
        const lis=[...document.querySelectorAll("#cited-list li")];
        if(lis.length!==group.length) throw Error("Wrong number of pairs");
        for(let i=0;i<lis.length;i++) {
          const p=group[i],li=lis[i];
          if(li.querySelector("a").hash!=="#pair-"+key+"-"+p.target ||
             li.classList.contains("delivered")!==(p.cited<=here) ||
             !li.querySelector("small").textContent.endsWith(p.cited<=here?"Delivered":"Still to come")) {
            throw Error("Wrong status "+key+" "+p.target+" "+here);
          }
        }
        checked++;
      }
    }
    return {fileDays:checked,cases:readings.length,pairs:pairs.length,passages:pairs.flatMap(p=>p.sites).length};
  },source.pairs);
  assert.deepEqual([audit.cases,audit.pairs,audit.passages],[51,92,97]);
  return audit;
}

async function printState(page) {
  await visit(page,"decisions?year=2025");
  const state=await page.evaluate(()=>{
    const rows=[...document.querySelectorAll("#judgments>details")];
    const first=rows.find(r=>!r.hidden);
    first.open=true;
    const snapshot=()=>rows.map(r=>[r.hidden,r.open]);
    const before=snapshot();
    dispatchEvent(new Event("beforeprint"));
    const expanded=rows.every(r=>r.dataset.year==="2025"?!r.hidden&&r.open:r.hidden&&!r.open);
    dispatchEvent(new Event("afterprint"));
    return [expanded,JSON.stringify(before)===JSON.stringify(snapshot())];
  });
  assert.deepEqual(state,[true,true]);
}

async function arithmetic(page) {
  await visit(page,"rules");
  const original=load("formal").studies;
  const number=await page.evaluate(studies=>{
    let n=0;
    for(const data of studies) {
      const form=document.querySelector('[data-rule="'+data.id+'"]');
      if(form.hidden) throw Error("Missing "+data.id);
      const select=form.elements.example;
      for(const [i,example] of data.examples.entries()) {
        select.value=String(i);
        select.dispatchEvent(new Event("change",{bubbles:true}));
        const result=form.querySelector("[data-result]").textContent;
        if(result!==example.result || form.querySelector(".answer [data-reason]").textContent!==example.reason)
          throw Error(data.id+" example "+i+" returned "+result);
        if(data.id==="tax") {
          const tests=[...form.querySelectorAll(".rivals dd")].map(d=>d.textContent.includes("Continues"));
          if(JSON.stringify(tests)!==JSON.stringify(Object.values(example.alternatives))) throw Error("Rival tests for "+i);
        }
        n++;
      }
    }
    return n;
  },original);
  assert.equal(number,17);
  const tax=page.locator("[data-rule=tax]");
  await tax.locator("[name=assessed]").fill("£9,007,199,254,740,994.99");
  await tax.locator("[name=deducted]").fill("9,007,199,254,740,000");
  await contains(tax.locator(".workings"),"£994.99");
  await tax.locator("[name=assessed]").fill("5,00");
  await contains(tax.locator("[data-result]"),"Check the amounts");
  assert.equal(await tax.locator(".workings dd").count(),0);
  const repair=page.locator("[data-rule=repair]");
  await repair.locator("[name=limit]").fill("30");
  await repair.locator("[name=request]").fill("12");
  await repair.locator("[name=receipt]").fill("");
  await contains(repair.locator("[data-result]"),"Waiting for receipt");
  await repair.locator("[name=receipt]").fill("11");
  await contains(repair.locator("[data-result]"),"Outside the model");
  return number;
}

async function days(page) {
  await visit(page,"calendar?date=2025-01-01");
  const n=await page.evaluate(()=>{
    const dates=JSON.parse(document.querySelector("#days").textContent);
    const field=document.querySelector("#start-day");
    const cells=[...document.querySelectorAll("[data-day]")];
    if(cells.length!==7) throw Error("Incomplete date rows");
    const formatter=new Intl.DateTimeFormat("en-GB",{timeZone:"UTC",weekday:"short",day:"numeric",month:"short",year:"numeric"});
    for(const r of dates) {
      field.value=r[0]; field.dispatchEvent(new Event("input",{bubbles:true}));
      for(const cell of cells) {
        const expected=formatter.format(Date.parse(r[cell.dataset.day]+"T12:00:00Z"));
        if(cell.textContent!==expected) throw Error(r[0]+" / "+cell.dataset.day);
      }
      const strip=[...document.querySelectorAll(".day-run time")].map(t=>t.dateTime);
      if(strip[0]!==r[5]|| strip.at(-1)!==r[6]) throw Error("Closing interval "+r[0]);
    }
    return dates.length;
  });
  assert.equal(n,638);
  assert(await page.locator('[data-step="1"]').isDisabled());
  await page.locator('[data-step="-1"]').click();
  assert.equal(await page.locator("#start-day").inputValue(),"2026-09-29");
  await visit(page,"calendar?date=2026-10-01");
  assert.equal(await page.locator("#start-day").getAttribute("aria-invalid"),"true");
  assert(await page.locator(".date-results").isHidden());
  return n;
}

async function cases(page) {
  const counts=[];
  for(const [name,expected] of [["boundary",27],["liberty",256]]) {
    await visit(page,name);
    const n=await page.evaluate(()=>{
      const panel=document.querySelector(".try-case");
      const cottage=panel.id==="cottage";
      const states=JSON.parse(panel.dataset.rows);
      const fields=[...panel.querySelectorAll("input,select")];
      if(panel.hidden) throw Error("Decision panel hidden");
      const outcomes={
        neither:"Neither reading passes.",both:"Both readings pass.",split:"Only B passes.",
        "neither,split,both":"All three outcomes are possible."
      };
      for(const [key,row] of Object.entries(states)) {
        fields.forEach((e,i)=>{if(cottage)e.value=key[i];else e.checked=key[i]==="1";});
        fields[0].dispatchEvent(new Event("change",{bubbles:true}));
        const short=panel.querySelector("[data-result]").textContent;
        const why=panel.querySelector("[data-why]").textContent;
        if(!why || why==="undefined" || !short)throw Error(key+" has no reason");
        if(cottage) {
          const visible=[...panel.querySelectorAll(".belief-years span")].map(e=>e.dataset.value).join("");
          const answer=outcomes[row.join(",")];
          if(visible!==key[0]+key[1].repeat(9)+key[2] || (answer && short!==answer))
            throw Error(key+" "+short);
          if(!answer && !short.startsWith("Either ")) throw Error("Partial evidence "+key);
        } else {
          const answers=[...panel.querySelectorAll("[data-answer]")].map(e=>e.dataset.value).join("");
          if(answers!==row[1] || short!==row[0]+" of 64 answer sheets fit."
              || why.includes("expressly reserved")!==row[2] || why.includes("The express overruling is present")!==row[3])
            throw Error(key+" "+answers+" "+why);
        }
      }
      return Object.keys(states).length;
    });
    assert.equal(n,expected);
    counts.push(n);
  }
  await visit(page,"references?label=xxviii#lookup");
  await contains(page.locator('[data-by=label] strong'),"Item 30");
  await contains(page.locator('[data-by=position] strong'),"Item 28");
  const tests=await page.evaluate(()=>{
    const f=document.getElementById("lookup");
    const data=JSON.parse(f.dataset.lists);
    const control=f.querySelector("[name=list]"),select=f.querySelector("[name=label]");
    let n=0;
    for(const d of data) {
      control.value=d.id; control.dispatchEvent(new Event("change",{bubbles:true}));
      for(const r of d.rows) {
        select.value=r.label; select.dispatchEvent(new Event("change",{bubbles:true}));
        const direct=f.querySelector("[data-by=label] p").textContent;
        const counted=f.querySelector("[data-by=position] p").textContent;
        if(direct!==r.opening || counted!==(r.count?d.rows[r.count-1].opening:"This label is not an ordinary Roman numeral."))
          throw Error(d.id+" label "+r.label);
        n++;
      }
    }
    return n;
  });
  assert.equal(tests,40);
  counts.push(tests);
  return counts;
}

async function history(page) {
  await visit(page,"histories#dates");
  for(const when of ["baseline","review","all"]) {
    await page.locator('[data-when="'+when+'"]').click();
    const valid=await page.evaluate(()=>{
      const f=document.querySelector("#account-dates");
      const {events,sources}=f.elements;
      return [...document.querySelectorAll("[data-occurred]")].every(row=>{
        const expected=row.dataset.occurred>events.value?"Later event":row.dataset.witness>sources.value?"Later account":"Included";
        return row.querySelector(".date-status").textContent===expected;
      });
    });
    assert(valid);
  }
  const cutoff=page.locator("#settlement [name=settled]");
  for(const [date,inside] of [["2009-06-16",2],["2009-06-17",1],["2011-12-13",1],["2011-12-14",0]]) {
    await cutoff.fill(date);
    const outcomes=await page.locator("#settlement dd").allTextContents();
    assert.equal(outcomes.length,2);
    assert.equal(outcomes.filter(t=>t.startsWith("Within")).length,inside);
  }
  await cutoff.fill("2025-01-02");
  await contains(page.locator("#settlement [role=status]"),"no later than");
}

async function secondCopy(page) {
  const originals=load("copies").instruments;
  const add=load("second-copy").attribute_changes;
  await visit(page,"atlas?repeat=metadata#instruments");
  assert.equal(await visible(page,"acts"),14);
  for (const [criterion,size] of [["identical",10],["order",32],["dates",4],["note",1]]) {
    await page.locator('#instruments [name=repeat]').selectOption(criterion);
    assert.equal(await visible(page,"acts"),size);
    assert.equal(new URL(page.url()).searchParams.get("repeat"),criterion);
  }
  await page.locator('#acts [data-item]:visible a').click();
  await page.waitForURL(/atlas-ukpga-1990-43\.html$/);
  await page.locator('a[href="#copies"]').first().click();
  await contains(page.locator("#copies[open]"),"8 removals and 1 edit.");
  const groups=new Map();
  for(const {uri,fields} of add) {
    const id=uri.split("/").slice(0,3).join("/");
    if(!groups.has(id)) groups.set(id,[]);
    groups.get(id).push({row:"p-"+uri.split("/").slice(3).join("-"),date:fields.versionEnd[1]});
  }
  assert.equal(groups.size,4);
  let count=0;
  for(const [id,items] of groups) {
    await visit(page,"atlas-"+id.replaceAll("/","-")+"#copies");
    const comparison=page.locator("#copies[open]");
    const counts=originals[id].metadata.effects.counts;
    await contains(comparison,counts[0]===counts[1] ? "Both copies list "+counts[0] : counts[1]+" in the second.");
    await comparison.locator('a[href*="status=end"]').click();
    await page.waitForURL(/status=end#provisions$/);
    await page.waitForLoadState("load");
    assert.equal(await visible(page,"addresses"),items.length,id);
    for(const {row,date} of items) {
      const text=new Intl.DateTimeFormat("en-GB",{dateStyle:"long",timeZone:"UTC"}).format(new Date(date));
      await contains(page.locator("#"+row+' a[href="#copies"]:visible'),text);
      count++;
    }
  }
  assert.equal(count,16);
  await visit(page,"atlas-ukpga-2003-44#copies");
  await contains(page.locator("#copies[open]"),"Both copies list 197 records");
  await contains(page.locator("#copies[open]"),"3 additions, 3 removals and 45 edits");
  await visit(page,"atlas-ukpga-1990-43?addresses-status=shared#provisions");
  assert.equal(await visible(page,"addresses"),2);
  assert.equal(await page.locator('#p-section-153 a[href^="shared.html#"]:visible').count(),3);
  return {groups:groups.size,dates:count};
}

async function paths(page) {
  await visit(page,"atlas");
  const counts=await page.evaluate(()=>{
    const form=document.querySelector("#trace form");
    const {from,to,mode}=form.elements;
    const records=JSON.parse(document.querySelector("#reference-map").textContent);
    const ids=[...from.options].map(o=>o.value);
    const n=ids.length;
    const results={};
    const output=document.querySelector(".chain");
    for(const option of mode.options) {
      mode.value=option.value;
      const edges=records.filter(r=>mode.value==="expanded"||r[2].includes(mode.value));
      // All-pairs dynamic programming supplies the expected distance, independently
      // of the site's breadth-first route builder and ordering of successors.
      const dist=Array.from({length:n},(_,i)=>ids.map((_,j)=>i===j?0:Infinity));
      const allowed=new Set(edges.map(([s,t])=>s+">"+t));
      for(const [s,t] of edges) if(s!==t) dist[ids.indexOf(s)][ids.indexOf(t)]=1;
      for(let k=0;k<n;k++)for(let i=0;i<n;i++)for(let j=0;j<n;j++)
        dist[i][j]=Math.min(dist[i][j],dist[i][k]+dist[k][j]);
      let mapped=0;
      for(let i=0;i<n;i++)for(let j=0;j<n;j++) {
        from.value=ids[i];to.value=ids[j];
        form.dispatchEvent(new Event("change",{bubbles:true}));
        const hops=[...output.querySelectorAll(".edge")];
        const expected=dist[i][j];
        const count=Number.isFinite(expected)?expected:0;
        if(hops.length!==count)throw Error([ids[i],ids[j],mode.value,hops.length,expected].join(" "));
        if(!hops.length) {
          const reason=document.querySelector(".route-result").textContent;
          if(!reason.startsWith(i===j?"Both selections":"No route")) throw Error(reason);
          continue;
        }
        const trail=[...output.querySelectorAll("li>a:first-child")].map(a=>a.getAttribute("href").slice(6,-5).replaceAll("-","/"));
        if(trail[0]!==ids[i]||trail.at(-1)!==ids[j]||trail.length!==hops.length+1)
          throw Error("Incorrect endpoints "+trail);
        hops.forEach((a,k)=>{
          if(!allowed.has(trail[k]+">"+trail[k+1]) || !a.href.endsWith("#to-"+trail[k+1].replaceAll("/","-")))
            throw Error(a.href);
        });
        mapped++;
      }
      results[mode.value]={pairs:n*n,connected:mapped,links:edges.length};
    }
    return results;
  });
  assert.deepEqual(Object.keys(counts),["core","html","markers","unflagged","exclude","tags","expanded"]);
  assert.deepEqual(Object.values(counts).map(c=>c.pairs),Array(7).fill(3721));
  assert.deepEqual(Object.values(counts).map(c=>c.links),[358,356,339,341,349,17,371]);
  assert.deepEqual(Object.values(counts).slice(0,5).map(c=>c.connected),[2767,2767,2609,2713,2713]);
  return counts;
}

async function datedAtlas(page) {
  for (const [from,via] of [["ukpga/1988/50","Social Security Contributions and Benefits Act 1992"],
                          ["ukpga/1990/43","Local Government Act 1972"]]) {
    await visit(page,"atlas?from="+encodeURIComponent(from)+"&to=ukpga%2F1996%2F18&mode=core#trace");
    const route=page.locator("#trace");
    await contains(route.locator(".route-result"),"One direct reference");
    await contains(route.locator(".chain .edge"),"Earlier wording in the XML");
    await route.locator("select[name=mode]").selectOption("html");
    await contains(route.locator(".route-result"),"2 steps");
    await contains(route.locator(".chain"),via);
    assert((await route.locator("[data-permalink]").getAttribute("href")).endsWith("mode=html#trace"));
    await route.locator("select[name=mode]").selectOption("core");
    await route.locator(".chain .edge").click();
    await page.waitForURL(/#to-ukpga-1996-18$/);
    await page.waitForLoadState("load");
    const record=page.locator("#to-ukpga-1996-18[open]");
    await contains(record.locator(".former-words"),"Earlier wording retained in the XML");
    assert(await record.locator(".former-tag").isVisible());
  }
  const data=load("title-dates");
  const groups=Map.groupBy(data.records,r=>r.origin.split("/").slice(0,3).join("-"));
  let former=0,later=0;
  for (const [instrument,items] of groups) {
    await visit(page,"atlas-"+instrument);
    for (const [outcome,marker] of [["dots",".former-tag"],["heading",".later-tag"]]) {
      const links=await page.locator(marker+" a").evaluateAll(nodes=>nodes.map(a=>a.getAttribute("href")));
      const want=items.filter(r=>r.outcome===outcome).flatMap(r=>r.numbers.map(()=>outcome==="dots"?r.before.url:r.on.url));
      assert.deepEqual(links.sort(),want.sort(),instrument);
      if (outcome==="dots") former+=links.length; else later+=links.length;
    }
    assert.equal(await page.locator(".former-words a[data-pinpoint]").count(),items.filter(r=>r.outcome==="dots").length);
  }
  assert.deepEqual([former,later],[16,18]);
  return {former,later};
}

async function pairedCases(page) {
  const records=load("whole-readings").records;
  const locators=load("judgment-locations").records;
  const reviews=load("court-objections").records;
  const agreed=load("same-proposition");
  await visit(page,"readings");
  const parsed=await page.locator("#assessments>details").evaluateAll(list=>list.map(el=>{
    const links=area=>[...area.querySelectorAll(".pin-list a")].map(a=>
      [Number(/\[(\d+)\]/.exec(a.textContent)[1]),a.getAttribute("href"),a.classList.contains("focal")]);
    return {
      key:el.id,
      arms:[...el.querySelectorAll(".paired-claims section")].map(s=>links(s)),
      compare:links(el.querySelector(".pair-compare")||document.createElement("div")),
      review:[...el.querySelectorAll(".later-review")].map(d=>[d.id,links(d)]),
      html:el.querySelector(".case-sources a").getAttribute("href"),
    };
  }));
  assert.equal(parsed.length,130);
  let occurrences=0, checks=0, comparisons=0;
  for (const [i,r] of records.entries()) {
    const l=locators[i],row=parsed[i];
    assert.equal(row.key,"case-"+r.key);
    assert.equal(r.citation,l.citation);
    assert.equal(row.html,l.html+l.pins[0].fragment);
    const expected=(numbers,pins,focus)=>numbers.map(n=>{
      const p=pins.find(t=>t.number===n);
      return [n,l.pdf+"#page="+(p.intended_page??p.page),n===focus];
    });
    for(const [j,a] of [r.web,r.paper].entries()) {
      assert.deepEqual(row.arms[j],expected(a.pin,l.pins,a.focus));
      occurrences+=a.pin.length;
    }
    const point=agreed.find(q=>q.citation===r.citation);
    assert.deepEqual(row.compare,point?expected(point.pin,[...l.pins,...point.additional]):[]);
    comparisons+=row.compare.length;
    assert.deepEqual(row.review.map(([key])=>key),r.reviews);
    for(const [key,pins] of row.review) {
      const note=reviews.find(n=>n.id===key);
      assert.equal(note.citation,r.citation);
      assert.deepEqual(pins,expected(note.pin,note.pins,note.focus));
      checks+=pins.length;
    }
  }
  assert.deepEqual([occurrences,comparisons,checks],[1593,189,1028]);
  await page.locator('table a[href*="finding=none-yes"]').click();
  await page.waitForURL(/finding=none-yes#register$/);
  await page.waitForLoadState("load");
  assert.equal(await visible(page,"assessments"),2);
  await page.locator('#case-2025-49>summary').click();
  await page.locator('#referee-2025-49>summary').click();
  await contains(page.locator('#referee-2025-49 .case-review'),"Chimi");
  await visit(page,"readings?year=2025&screen=neither&finding=positive#register");
  assert.equal(await visible(page,"assessments"),8);
  await visit(page,"readings?year=2025&screen=both#referee-2024-43");
  await contains(page.locator("#case-2024-43[open] #referee-2024-43[open] .case-review"),"Bullock");
  assert(await page.locator("#referee-2024-43 .case-review a[href*='/fam/2020/1134']").isVisible());
  await visit(page,"readings?year=2025&screen=both&finding=distinct#register");
  assert.equal(await visible(page,"assessments"),2);
  await page.locator('#case-2025-33>summary').click();
  await contains(page.locator('#case-2025-33 .pair-compare'),"Wood");
  await page.locator('#case-2025-33 a[href^="decisions."]').click();
  await page.waitForURL(/decisions.html#uksc-2025-33$/);
  await page.waitForLoadState("load");
  await page.locator('#uksc-2025-33[open] a[href^="readings."]').click();
  await page.waitForURL(/readings.html#case-2025-33$/);
  await page.waitForLoadState("load");
  assert(await page.locator("#case-2025-33 .focal").first().isVisible());
  const cross=load("matching-cases");
  const wanted=new Set(agreed.filter(q=>q.overlap==="same" && q.authority==="shared" &&
    reviews.some(n=>n.citation===q.citation && n.group==="objections" && n.web==="holds" && n.paper==="holds")).map(q=>q.citation));
  assert.equal(wanted.size,47);
  const matched=records.filter(r=>wanted.has(r.citation)).map(r=>"case-"+r.key);
  assert.equal(cross.summary.all.all_three,matched.length);
  assert.deepEqual(await page.locator('#assessments [data-finding*="matched"]').evaluateAll(es=>es.map(e=>e.id)),matched);
  for(const [value,ids] of [["undecided",["case-2024-19","case-2025-47"]],["related",["case-2024-3","case-2026-13"]]]) {
    await visit(page,"opening#the-two-lists-of-49");
    await page.locator('a[href="readings.html?finding='+value+'#register"]').click();
    await page.waitForURL("**/readings.html?finding="+value+"#register");
    await page.waitForLoadState("load");
    assert.deepEqual(await page.locator("#assessments>[data-item]:visible").evaluateAll(es=>es.map(e=>e.id)),ids);
    await page.locator("#"+ids[0]+">summary").click();
    await page.locator("#"+ids[0]+' .pair-compare a[href^="opening."]').click();
    await page.waitForURL("**/opening.html#the-two-lists-of-49");
  }
  return {cases:records.length,occurrences,checks,comparisons,shared:matched.length};
}

async function openingChoices(page) {
  const data=load("whole-readings");
  await visit(page,"opening#compare");
  const runs=await page.evaluate(({periods,records})=>{
    const box=document.querySelector("#compare");
    const {period, rule}=box.querySelector("form").elements;
    const change=node=>node.dispatchEvent(new Event("change",{bubbles:true}));
    let trials=0;
    for(const [year,stats] of Object.entries(periods)) {
      period.value=year;
      change(period);
      const rows=records.filter(r=>year==="all"||r.year===Number(year));
      for(const [model,m] of Object.entries(stats.models)) {
        rule.value=model;
        change(rule);
        const choices=Array.from(box.querySelectorAll("[data-choices] input"));
        const possible=rows.filter(r=>r.models[model]==="open").map(r=>r.key);
        if(possible.join()!==choices.map(c=>c.value).join()) throw Error("Wrong doubtful list "+year+model);
        const narrow=stats.lists.narrow.opened,wide=stats.lists.wide.opened;
        const seen=new Set();
        const test=()=>{
          const selected=rows.filter(r=>r.models[model]==="yes"||
            (r.models[model]==="open"&&choices[possible.indexOf(r.key)].checked));
          const a=selected.filter(r=>r.search==="both").length;
          const b=selected.filter(r=>r.search!=="neither").length;
          const n=selected.length;
          change(choices[0]);
          const expected=[[a,n],[a,narrow],[b,n],[b,wide]];
          const cells=box.querySelectorAll("[data-measure]");
          if(cells.length!==4)throw Error("Missing rates");
          cells.forEach((cell,i)=>{
            const [num,den]=expected[i];
            if(cell.querySelector("b").textContent!==num+" of "+den||
              Math.abs(parseFloat(cell.querySelector(".rate-strip span").style.width)-100*num/den)>.001)
              throw Error("Different fraction for "+year+" "+model+" "+num+"/"+den);
          });
          const summary=box.querySelector(".rate-summary").textContent;
          if(!summary.includes("finds "+(b-a)+" more")||!summary.includes("miss "+(n-b)+" of the "+n+"."))
            throw Error(summary);
          const comparison=a*wide===b*narrow?"same proportion":a*wide>b*narrow?"narrow list":"wider list";
          if(!summary.includes(comparison))throw Error(summary);
          seen.add([a,b,n].join());
          trials++;
        };
        if(m.resolutions<=1024) {
          for(let mask=0;mask<m.resolutions;mask++) {
            choices.forEach((c,i)=>{c.checked=!!(mask&(1<<i));});
            test();
          }
        } else {
          // One real checkbox assignment for each achievable triple of counts.
          const groups=["both","added","neither"].map(s=>choices.filter(c=>c.dataset.bucket===s));
          function enumerate(i) {
            if(i===groups.length)return test();
            const group=groups[i];
            for(let n=0;n<=group.length;n++) {
              group.forEach((c,k)=>{c.checked=k<n;});
              enumerate(i+1);
            }
          }
          enumerate(0);
        }
        if(seen.size!==m.triples)throw Error("Incomplete triple table for "+year+"/"+model);
      }
    }
    return trials;
  },data);
  await visit(page,"opening?period=2024&rule=same_point&include=2024-19%2C2024-28#compare");
  const box=page.locator("#compare");
  await contains(box.locator("[role=status]"),"wider list has a higher");
  await box.locator('input[value="2024-28"]').uncheck();
  await contains(box.locator("[role=status]"),"same proportion");
  await box.locator("button[type=reset]").click();
  assert.equal(await box.locator('select[name="period"]').inputValue(),"2025");
  await box.locator("summary").click();
  await box.locator('[data-fill="added"]').click();
  await contains(box.locator("[role=status]"),"7 more positive");
  await contains(box.locator("[data-number]"),"3 of 5");
  const link=await box.locator("[data-permalink]").getAttribute("href");
  assert(link.endsWith("include=2025-15%2C2025-30%2C2025-43#compare"));
  await box.locator("[data-permalink]").click();
  await page.waitForURL(/include=.*2025-43#compare$/);
  await page.waitForLoadState("load");
  assert.equal(await box.locator("input:checked").count(),3);
  await box.locator("[data-fill=none]").click();
  await contains(box.locator("[data-number]"),"0 of 5");
  await box.locator("[data-fill=all]").click();
  await contains(box.locator("[data-number]"),"5 of 5");
  await box.locator("[data-bar=wide] a").click();
  await page.waitForURL(/readings.html\?year=2025&screen=wide#register$/);
  await page.waitForLoadState("load");
  await contains(page.locator(".filter-count"),"21 matching");
  return {trials:runs};
}

async function pageFinder(page) {
  const pages=load("paragraphs").records;
  const attachment=load("skykick");
  const changed=load("edition-checks");
  await visit(page,"paragraphs");
  // Try the full locator map against the published evidence and compare
  // every link in the script-free grouped index to its own paragraph range.
  const samples=await page.evaluate(({pages,attachment,changed})=>{
    const form=document.querySelector("#page-form");
    const {judgment,para}=form.elements;
    const part=document.querySelector('[name="part"]');
    const hits=new Set(changed.flatMap(c=>c.paragraphs.map(n=>c.citation+" "+n)));
    const field=name=>document.querySelector("[data-"+name+"]");
    const pdf=field("pdf"), printed=field("print"), first=field("prev"), last=field("next");
    const variant=document.querySelector(".wording-note"), annotated=field("difference");
    const index=new Set();
    let totals=0,differences=0,groups=0;
    for(const b of [...pages,attachment]) {
      const appendix=b===attachment;
      const key=b.citation.replace(/^\[(\d+)\] UKSC (\d+)$/,"$1-$2");
      const root=document.querySelector("#book-"+key);
      const section=appendix?".appendix-pages":".para-list>.para-pages";
      const ranges=root.querySelectorAll(section+">a");
      const previous=totals;
      const entries=Object.entries(b.paragraphs);
      for(const [number,expected] of entries) {
        const address=b.citation+" "+number;
        judgment.value=b.citation;
        para.value=number;
        part.value=appendix?"appendix":"reasons";
        form.dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}));
        const k=Number(number);
        if(!pdf.href.endsWith("#page="+expected.page) || pdf.href.split("#")[0]!==b.pdf ||
            pdf.closest(".para-result").hidden || printed.textContent!=="Printed page "+expected.printed ||
            first.disabled!==(k===1) || last.disabled!==(k===entries.length) ||
            !field("share").href.endsWith("?case="+key+"&para="+number+(appendix?"&part=appendix":"")+"#lookup"))
          throw Error("Page lookup failed "+address);
        if(variant.hidden===hits.has(address))throw Error("Edition note "+address);
        if(!variant.hidden) {
          if(!annotated.href.includes("editions.html#variant-"+key+"-"))throw Error("Edition address "+address);
          differences++;
        }
        totals++;
      }
      let start=1;
      for(const a of ranges) {
        const label=a.querySelector("b").lastChild.textContent;
        const [,x,y]=/^\[(\d+)(?:–(\d+))?\]$/.exec(label);
        if(start!==Number(x))throw Error("Uncovered paragraph "+b.citation+" "+start);
        for(let j=Number(x);j<=Number(y||x);j++){
          const e=b.paragraphs[j];
          if(a.href!==b.pdf+"#page="+e.page ||
              !a.textContent.includes("PDF page "+e.page+" / printed page "+e.printed))
            throw Error("Index mismatch "+b.citation+" "+j);
          start++;
        }
        if(!appendix && index.has(a.href))throw Error("Repeated main group "+a.href);
        index.add(a.href);
        groups++;
      }
      if(start!==totals-previous+1)throw Error("Truncated page list "+key);
    }
    return {totals,differences,groups};
  },{pages,attachment,changed});
  assert.deepEqual(samples,{totals:16705,differences:23,groups:4947});
  await page.locator("#lookup [data-clear]").click();
  const book=page.locator('#lookup input[name=judgment]'), para=page.locator('#lookup input[name=para]');
  const go=page.locator('#lookup button[type=submit]');
  const report=page.locator('#lookup [role=status]');
  await book.fill("Lipton");
  await page.locator("#lookup .para-hints button").click();
  assert.equal(await para.evaluate(el=>el===document.activeElement),true);
  await para.fill("52");
  await go.click();
  await contains(report,"PDF page 17, printed page 16");
  await page.locator("#lookup [data-next]").click();
  await contains(report,"paragraph 53, PDF page 20");
  await page.locator("#lookup [data-prev]").click();
  await contains(report,"paragraph 52, PDF page 17");
  await book.fill("[2025] UKSC 8 [23]");
  await go.click();
  await contains(report,"two paragraph numbers differ");
  assert(await page.locator("#lookup .para-result").isHidden());
  await para.fill("");
  await go.click();
  await contains(report,"PDF page 10, printed page 9");
  const later=page.locator("#lookup [data-later]");
  assert(await later.isVisible());
  assert((await later.getAttribute("href")).endsWith("#page=11"));
  await page.locator("#lookup [data-difference]").click();
  await page.waitForURL(/editions.html#variant-2025-8-23$/);
  await page.waitForLoadState("load");
  const comparison=page.locator("#variant-2025-8-23");
  assert(await comparison.locator(".variant-body").isVisible());
  await contains(comparison,"Article 5(4)");
  assert.equal(await page.locator("#variants>details").count(),18);
  await visit(page,"paragraphs?case=2024-36&para=476#lookup");
  await contains(report,"PDF page 135, printed page 134");
  await page.locator("#lookup [data-switch]").click();
  await page.waitForURL(/case=2024-36&para=1&part=appendix#lookup$/);
  await page.waitForLoadState("load");
  await contains(report,"PDF page 124, printed page 123");
  await page.locator('#lookup select[name="part"]').selectOption("reasons");
  await contains(report,"paragraph 1, PDF page 6, printed page 5");
  await page.locator("#lookup [data-example='2026-13-117']").click();
  await contains(report,"page 38, printed page 36");
  await para.fill("138");
  await go.click();
  await contains(report,"1 to 137");
  await visit(page,"paragraphs?case=2023-1&para=1#lookup");
  await contains(report,"outside the index");
  await visit(page,"paragraphs?case=2024-1&para=2&part=appendix#lookup");
  await contains(report,"part is unavailable");
  return samples;
}

async function contribution(page) {
  await visit(page,"contribution#try-the-dates");
  const figure=page.locator("#try-the-dates");
  const pick=async(name,day)=>figure.locator('input[name="'+name+'"][value="'+(day??"")+'"]').check();
  const result=async()=>figure.locator("dd strong").allTextContents();
  const name=n=>({3:"Monday",7:"Friday"})[n] || "No date";
  const printed=await figure.locator("dt a").evaluateAll(as=>as.map(a=>a.hash));
  assert.deepEqual(printed,["#page=73","#page=66","#page=67"]);
  let combinations=0;
  for(const g of [3,7,null]) for(const p of [3,7,null]) for(const yes of [true,false]) {
    await pick("agreement",g);
    await pick("payment",p);
    await pick("admission",yes?"yes":"no");
    const first=[p,g].filter(d=>d!==null).sort((a,b)=>a-b).at(0);
    assert.deepEqual(await result(),[yes?g:null,g,first].map(name));
    if(g===7 && p===3) await contains(figure.locator("[data-question]"),"After full payment");
    combinations++;
  }
  const examples=load("payment-cases").examples;
  for(const example of examples) {
    const when=kind=>example.events.find(e=>e.kind===kind)?.day;
    await pick("agreement",when("agreement"));
    await pick("payment",when("payment"));
    await pick("admission",example.admission?"yes":"no");
    assert.deepEqual(await result(),[example.earlier,example.later,example.judicial].map(name));
  }
  await figure.locator("[data-reset]").click();
  assert.deepEqual(await result(),["Monday","Monday","Monday"]);
  await figure.locator('input[name="agreement"]:checked').focus();
  await page.keyboard.press("ArrowRight");
  assert.deepEqual(await result(),["Friday","Friday","Friday"]);
  await page.keyboard.press("ArrowRight");
  assert.deepEqual(await result(),["No date","No date","Friday"]);
  await contains(figure.locator('[role="status"]'),"Court, Friday");
  return {combinations,examples:examples.length};
}

async function directions(page) {
  const rows=load("follow").rows, notes=load("follow-pages");
  const other=load("follow-others").rows, later=load("follow-notes");
  const books=Object.fromEntries(load("paragraphs").records.map(b=>[b.citation,b]));
  const anchor=k=>"dir-"+k.replaceAll(".","-");
  const where="directions-list";
  await visit(page,"directions");
  const alternatives=load("language-reports").direction_register;
  const result=await page.evaluate(({rows,notes,books,other,later,alternatives})=>{
    const count={phrases:0, second:0, pages:0, separate:0, cases:0};
    const list=document.querySelector("#directions-list");
    const byId=(node,sel)=>[...node.querySelectorAll(sel)].map(a=>a.getAttribute("href"));
    const distinct=new Set();
    for(const [i,[k,v]] of Object.entries(rows).entries()){
      const [y,n]=k.split("."), cite="[20"+y+"] UKSC "+n;
      const b=books[cite], node=list.children[i];
      const check=(value,what)=>{if(!value)throw Error(k+" "+what);};
      check(node.id==="dir-"+k.replaceAll(".","-"),"sequence");
      check(node.dataset.answer===v.reading[0] && node.dataset.case==="20"+y+"-"+n,"identity");
      distinct.add(node.dataset.case);
      check(node.textContent.includes(v.reading[2]),"first explanation");
      if(v.challenge) {
        check(node.textContent.includes(v.challenge[2]),"second explanation");
        check(!!node.querySelector(".dir-confirm")===(v.challenge[0]===v.reading[0]),"disclosure");
        count.second++;
      }
      const url=p=>b.pdf+"#page="+p;
      check(byId(node,".dir-opens>div:first-child a")[0]===url(v.pages[0]),"source sheet");
      const links=byId(node,".dir-opens>div:nth-child(2) a");
      const expected=other[k]?[]:[...v.targets,...(v.pdf||[])].map(x=>url(b.paragraphs[x].page));
      check(links.join("|")===expected.join("|"),"local targets");
      if(other[k]) {
        count.separate++;
        const ext=byId(node,".dir-docs:not(.dir-alternatives) a");
        const supplement=byId(node,".dir-alternatives a");
        check(JSON.stringify(supplement)===JSON.stringify((alternatives[k]||[]).map(e=>e.url)),"alternative publications");
        check(JSON.stringify(ext)===JSON.stringify(other[k].sources.map(e=>e[0])),"external evidence");
        check(node.textContent.includes(other[k].explanation),"external explanation");
      }
      const evidence=later.find(e=>e.keys.includes(k));
      if(evidence)check(node.textContent.includes(evidence.body),"further sources");
      const aids=byId(node,".dir-aids a");
      check(JSON.stringify(aids)===JSON.stringify((notes[k]||[]).map(a=>url(a.page))),"alternative pages");
      count.pages+=aids.length;
      count.phrases++;
    }
    count.cases=distinct.size;
    if(list.children.length!==count.phrases)throw Error("Extra direction");
    return count;
  },{rows,notes,books,other,later,alternatives});
  assert.deepEqual(result,{phrases:1378,second:202,pages:25,separate:25,cases:116});
  assert.equal(await visible(page,where),25);
  const f=page.locator('[data-filter="directions-list"]');
  const select=(name,val)=>f.locator('[name="'+name+'"]').selectOption(val);
  await select("answer","miss");
  assert.equal(await visible(page,where),22);
  await select("pattern","primary");
  assert.equal(await visible(page,where),21);
  await select("case","2025-49");
  const k="#dir-25-49-82-1";
  assert.equal(await visible(page,where),1);
  await page.locator(k+">summary").press("Enter");
  await page.locator(k+" .dir-confirm summary").press("Space");
  assert(await page.locator(k+" .dir-confirm p").isVisible());
  await page.locator(k+" .dir-related a").click();
  await tick(page);
  assert(await page.locator("#dir-25-49-80-1 .dir-read").isVisible());
  assert.equal(await f.locator('[name="answer"]').inputValue(),"");
  await select("check","change");
  assert.equal(await visible(page,where),9);
  await select("check","editions");
  assert.equal(await visible(page,where),4);
  await select("check","warning");
  assert.equal(await visible(page,where),8);
  await select("check","mixed");
  assert.equal(await visible(page,where),25);
  await select("check","");
  await select("pattern","supplementary");
  assert.equal(await visible(page,where),14);
  await select("answer","other");
  assert.equal(await visible(page,where),1);
  await contains(page.locator("#dir-25-15-71-r1"),"Broadmoor");
  await visit(page,"directions?case=2026-13&check=editions#"+anchor("26.13.25.r1"));
  assert.equal(await visible(page,where),4);
  assert(await page.locator("#dir-26-13-25-r1 .dir-read").isVisible());
  await visit(page,"directions#dir-25-17-20-1");
  assert(await page.locator("#dir-25-17-20-1 .dir-docs").isVisible());
  await visit(page,"paragraphs#book-2025-17");
  assert.equal(await page.locator('.para-list a[href^="directions.html"]').count(),116);
  await page.locator('#book-2025-17 a[href^="directions.html"]').click();
  await page.waitForURL("**/directions.html?case=2025-17#*");
  assert.equal(await visible(page,where),3);
  assert(await page.locator("#dir-25-17-13-1 .dir-body").isVisible());
  return result;
}

async function possibleReturns(page) {
  const results=load("possible-returns").find(r=>r.start==="Q3 2024").examples;
  // The first two fields are quarter and (possibly quoted) body. All other
  // columns in this particular public file are non-negative integers.
  const [header,...lines]=fs.readFileSync(path.join(site,"downloads/foi-panel.csv"),"utf8").trim().split(/\r?\n/);
  const fields=header.split(",").slice(2);
  const panel={};
  for(const line of lines) {
    const [q,...parts]=line.split(",");
    if(q!=="Q3 2024" && q!=="Q3 2025")continue;
    const cells=parts.splice(-fields.length);
    assert(cells.every(s=>/^\d+$/.test(s)));
    const body=parts.join(",").replace(/^"|"$/g,"").replaceAll('""','"');
    (panel[body] ||= {})[q]=Object.fromEntries(fields.map((k,i)=>[k,Number(cells[i])]));
  }
  assert.equal(Object.keys(panel).length,39);
  await visit(page,"followup#possible-returns");
  const fig=page.locator("#possible-returns");
  const runs=await fig.evaluate((root,{panel,results})=>{
    const on=(ok,why)=>{if(!ok)throw Error(why);};
    const one=sel=>root.querySelector(sel);
    const sum=xs=>xs.reduce((x,y)=>x+y,0);
    const presets=[...root.querySelectorAll("[data-example]")];
    const pick=one('[name="office"]');
    const extension=one('[name="extension"]');
    const parse=s=>Number(s.replaceAll(",","").replace("−","-").replace("%",""));
    const number=node=>parse(node.textContent);
    const names=[...pick.options].map(o=>o.text);
    on(names.length===39 && new Set(names).size===39,"39 offices");
    const periods=["Q3 2024","Q3 2025"];
    const rows=[...root.querySelectorAll(".return-sheet table")];
    let cells=0, states=0, min=99, max=0;
    const check=(reverse,closed)=>{
      const data=names.map(name=>periods.map((q,i)=>{
        const v=panel[name][q];
        const end=reverse.has(name)===(i===1)?"hi":closed?"closed_lo":"lo";
        return {n:v.eligible,broad:v["broad_"+end],full:v["full_"+end]};
      }));
      const falls={};
      for(const mode of ["broad","full"]) {
        const block=one('[data-series="'+mode+'"]');
        const rates=[];
        block.querySelectorAll(".return-line").forEach((line,i)=>{
          const total=sum(data.map(pair=>pair[i].n));
          const count=sum(data.map(pair=>pair[i][mode]));
          const rate=100*count/total;
          rates.push(rate);
          on(number(line.querySelector("small span"))===count,"numerator "+mode);
          on(Math.abs(number(line.querySelector("b"))-rate)<.00501,"rate "+mode);
          on(Math.abs(parse(line.querySelector("i").style.width)-2.5*rate)<.001,"bar "+mode);
        });
        const change=rates[1]-rates[0];
        on(Math.abs(number(block.querySelector("[data-change]"))-change)<.00501,"change");
        const below=data.map(([a,b])=>a[mode]*b.n>b[mode]*a.n);
        const five=data.filter(([a,b])=>20*(a[mode]*b.n-b[mode]*a.n)>=a.n*b.n);
        falls[mode]=below;
        const n=below.filter(Boolean).length;
        on(number(block.querySelector("[data-fell]"))===n,"fall count");
        on(number(block.querySelector("[data-five]"))===five.length,"five point count");
        if(mode==="broad"&&!closed) {min=Math.min(min,n);max=Math.max(max,n);}
      }
      const both=falls.full.filter((f,i)=>f&&falls.broad[i]).length;
      on(number(one("[data-both]"))===both,"same bodies on both measures");
      const name=names[pick.selectedIndex];
      for(const [i,table] of rows.entries()) {
        const published=panel[name][periods[i]];
        const selected=data[pick.selectedIndex][i];
        const matrix=[...table.tBodies[0].rows].map(r=>[...r.cells].slice(1).map(number));
        on(table.caption.textContent.includes(name),"office name");
        on(matrix.length===6 && matrix.flat().every(v=>Number.isInteger(v)&&v>=0),"table shape");
        ["full","partial","withheld","advice","absent","pending"].forEach((key,j)=>{
          on(sum(matrix[j].slice(0,3))===published[key] && matrix[j][3]===published[key],"outcome "+key);
        });
        ["met","extended","late","eligible"].forEach((key,j)=>{
          const total=sum(matrix.map(row=>row[j]));
          on(total===published[key] && number(table.tFoot.rows[0].cells[j+1])===total,"time "+key);
        });
        const full=matrix[0][0]+matrix[0][1];
        on(full===selected.full && full+matrix[1][0]+matrix[1][1]===selected.broad,"joint outcomes");
        if(closed)on(matrix[5][0]===0,"pending at deadline");
        cells+=18;
      }
      states++;
    };
    for (const closed of [false,true]) {
      if(extension.checked!==closed)extension.click();
      presets[0].click();
      let flipped=new Set();
      check(flipped,closed);
      for(const i of [1,2,0]) {
        presets[i].click();
        flipped=new Set(i===1?["National Archives"]:i===2?names:[]);
        check(flipped,closed);
        if(i<2) {
          const witness=results[closed?"closed_lo":"lo"][i?"swap_archive":"minimum"];
          on(witness.both_fell===number(one("[data-both]")),"case example");
        }
      }
      for(const [index,body] of names.entries()) {
        pick.selectedIndex=index;
        pick.dispatchEvent(new Event("change"));
        check(flipped,closed);
        one("[data-flip]").click();
        flipped.add(body);
        check(flipped,closed);
      }
    }
    return {states,cells,min,max};
  },{panel,results});
  assert.deepEqual(runs,{states:164,cells:5904,min:9,max:29});
  await fig.locator("[data-reset]").click();
  await fig.locator('[data-example="1"]').press("Enter");
  await contains(fig.locator('[data-series="full"] [data-change]'),"+1.89");
  await fig.locator('[name="office"]').selectOption({label:"Department for Work and Pensions"});
  await fig.locator("[data-flip]").click();
  await fig.locator('[name="extension"]').check();
  await fig.locator("summary").press("Space");
  await contains(fig.locator("caption").first(),"Department for Work");
  const href=await fig.locator("[data-share]").getAttribute("href");
  const saved=await fig.locator(".return-compare").innerText();
  await page.goto(href);
  assert.equal(await fig.locator(".return-compare").innerText(),saved);
  assert(await fig.locator('[name="extension"]').isChecked());
  await contains(fig.locator("[data-body]"),"Pensions");
  await visit(page,"followup?reverse=0.39&office=-1#possible-returns");
  await contains(fig.locator('[data-series="broad"] [data-change]'),"+2.25");
  await contains(fig.locator("[data-body]"),"National Archives");
  return runs;
}

async function assent(page) {
  const votes=load("assent");
  const first=load("assent-first").issues,second=load("assent-second").issues;
  await visit(page,"proof-library#assent");
  const link=page.locator('#assent a[href="assent.html#cover-the-names"]');
  await link.click();
  await page.waitForURL("**/assent.html#cover-the-names");
  const box=page.locator("#uncover");
  const checks=box.locator('input[name="judge"]');
  assert.equal(await checks.count(),3);
  for(let i=0;i<3;i++) assert.equal(await checks.nth(i).inputValue(),votes.joiners[i]);
  // Walk all subsets one check at a time, always by keyboard. The
  // remaining majorities are counted again from all 27 assignments.
  let state=0;
  for(const next of [0,1,3,2,6,7,5,4,0]) {
    if(state!==next) await checks.nth(Math.log2(state^next)).press("Space");
    state=next;
    const known=[1,2,4].filter(b=>state&b).length;
    const totals=[0,0,0];
    for(let i=0;i<27;i++) {
      const letters=[i%3,Math.floor(i/3)%3,Math.floor(i/9)];
      if(letters.some((v,n)=>v!==0 && (state&(1<<n)))) continue;
      const count=v=>letters.filter(x=>x===v).length;
      totals[1+count(0)>=4?0:2+count(1)>=4?1:2]++;
    }
    const row=box.locator("tr[data-current]");
    assert.equal(await row.getAttribute("data-step"),String(known));
    assert.deepEqual((await row.locator("td").allTextContents()).map(Number),totals);
    assert.equal(await box.locator(".joins-tally .known:not(.absent)").count(),1+known);
    await contains(box.locator("[data-known]"),(3-known)+" unknown");
    if(state===7) await contains(box.locator("[role=status]"),"Four judges");
  }
  const comparison=await page.evaluate(({a,b,v})=>{
    let pins=0,entries=0,changes=0;
    const require=(ok,msg)=>{ if(!ok) throw Error(msg); };
    for(const item of a) {
      const row=document.getElementById("opinion-"+item.id);
      const pair=b.find(x=>x.id===item.id);
      require(row && pair && pair.statement===item.statement && row.querySelector(".opinion-claim").textContent===item.statement,"question");
      const people=Array.from(row.querySelectorAll(".opinion-writer"));
      require(people.length===4,"opinions");
      let yes=0,changed=false;
      for(const [i,author] of v.writers.entries()) {
        require(people[i].querySelector("h3").textContent.startsWith(author),"name");
        const answers=Array.from(people[i].querySelectorAll(".opinion-reading"));
        if(item.readings[author].answer==="yes") yes+=i===0 ? 4 : 1;
        const diff=item.readings[author].answer!==pair.readings[author].answer;
        if(diff) {changes++;changed=true;require(author==="Lady Rose","writer changed");}
        for(const [j,source] of [item,pair].entries()) {
          const entry=source.readings[author], node=answers[j];
          require(node.querySelector("p").textContent===entry.reason,"reason");
          const label=node.querySelector("strong");
          require(label.textContent.toLowerCase()===entry.answer && label.classList.contains("changed")===diff,"answer");
          const targets=Array.from(node.querySelectorAll(".opinion-pins a"));
          require(targets.length===entry.pins.length,"paragraphs");
          entry.pins.forEach((n,k)=>{
            require(targets[k].href===v.pdf.url+"#page="+v.pages.paragraphs[n] && targets[k].textContent.includes("["+n+"]"),"reference "+n);
            pins++;
          });
          entries++;
        }
      }
      require(!!row.querySelector("summary small")===changed,"difference in "+item.id);
      require(Number.parseInt(row.querySelector(".opinion-count").textContent,10)===yes,"support "+item.id);
    }
    return {entries,changes,pins};
  },{a:first,b:second,v:votes});
  assert.equal(comparison.entries,104);
  assert.equal(comparison.changes,4);
  assert(comparison.pins>180);
  await page.locator('#judge-by-judge p a[href="#opinion-allowance"]').click();
  await page.waitForFunction(()=>document.getElementById("opinion-allowance").open);
  await page.reload();
  assert.deepEqual(await page.locator("#opinion-allowance .changed:visible").allTextContents(),["Silent","Inferred"]);
  return comparison;
}

async function holdings(page) {
  await visit(page,"management#five-flats");
  const figure=page.locator("#five-flats");
  const result=figure.getByRole("status");
  await contains(result,"2 of 5 flats count. One more needed.");
  await contains(result,"Flat 3 needs both B and C.");
  const third=figure.getByRole("combobox",{name:"C Flat 3 with B"});
  await third.selectOption("member");
  await contains(result,"3 of 5 flats count. Membership threshold met.");
  await figure.getByRole("combobox",{name:"D Flat 4"}).selectOption("omitted");
  await contains(result,"3 of 5 flats count. Membership threshold met.");
  await contains(result,"D was not invited.");
  const checked=await figure.evaluate(root=>{
    const fields=[...root.querySelectorAll("select")];
    const flats=[...root.querySelectorAll(".counted-flats > div")];
    const [headline,members,invites]=root.querySelector('[role=status]').children;
    let trials=0;
    for(let i=0;i<625;i++) {
      const choices=fields.map((field,j)=>field.selectedIndex=Math.floor(i/5**j)%5);
      fields[0].dispatchEvent(new Event("change",{bubbles:true}));
      const [a,b,c,d]=choices.map(n=>n===0);
      const total=2*a+(b&&c)+d;
      const expected=[a,a,b&&c,d,false];
      const who=choices.filter(n=>!n).length;
      const failed=choices.flatMap((n,j)=>n<3?[]:["ABCD"[j]+(n===3?" was invited late.":" was not invited.")]);
      if(!headline.textContent.startsWith(total+" of 5 flats") ||
        headline.textContent.includes("threshold met")!==(a&&(b&&c||d)) ||
        !members.textContent.startsWith(who+" member") ||
        members.textContent.includes("needs both")!==(b!==c) ||
        flats.some((flat,j)=>flat.classList.contains("credited")!==expected[j] ||
          (flat.querySelector("small").textContent==="Counts")!==expected[j]) ||
        invites.textContent!==(failed.length?failed.join(" "):choices.includes(2)
          ?"Invitations in time for everyone who needed one.":"No invitations needed on these facts.")) {
        throw Error("Five-flat example differs for "+choices.join("/")+" at "+root.querySelector('[role=status]').textContent);
      }
      trials++;
    }
    return trials;
  });
  assert.equal(checked,625);
  const uncertain=await figure.evaluate(root=>{
    const fields=[...root.querySelectorAll("select")];
    const flats=[...root.querySelectorAll(".counted-flats > div")];
    const [headline,members,invites]=root.querySelector('[role=status]').children;
    let total=0;
    for(let i=0;i<6**4;i++){
      const choices=fields.map((field,j)=>field.selectedIndex=Math.floor(i/6**j)%6);
      if(!choices.includes(5))continue;
      fields[0].dispatchEvent(new Event("change",{bubbles:true}));
      const completions=[];
      for(let mask=0;mask<16;mask++){
        const [a,b,c,d]=choices.map((x,j)=>x===0 || x===5 && Boolean(mask & (1<<j)));
        completions.push([a,a,b&&c,d,false]);
      }
      const counts=[...new Set(completions.map(row=>row.filter(Boolean).length))].sort();
      const status=new Set(counts.map(n=>n>=3));
      const expected=counts.length<3?counts.join(" or "):counts.slice(0,-1).join(", ")+" or "+counts.at(-1);
      const failed=choices.flatMap((n,j)=>[3,4].includes(n)?["ABCD"[j]+(n===3?" was invited late.":" was not invited.")]:[]);
      // Recover each alternative from the visible words. It must describe a
      // minimal way of deciding the file, even where two flats rise together.
      const alternatives=[...members.querySelectorAll("li")].map(item=>{
        const names=item.textContent.match(/\b[A-D]\b/g)||[];
        if(!names.length || names.some(name=>choices["ABCD".indexOf(name)]!==5))
          throw Error("Expected only missing names in "+item.textContent);
        const enough=item.textContent.startsWith("Enough if ");
        const bits=names.reduce((mask,name)=>mask|(1<<"ABCD".indexOf(name)),0);
        return {enough,bits};
      });
      for(let mask=0;mask<16 && status.size===2;mask++) {
        const found=alternatives.filter(({enough,bits})=>(bits&mask)===(enough?bits:0));
        const decision=completions[mask].filter(Boolean).length>=3;
        if(!found.length || found.some(item=>item.enough!==decision))
          throw Error("Wrong advice for "+choices+" completed with "+mask);
      }
      if(alternatives.some((x,i)=>alternatives.some((y,j)=>i!==j && x.enough===y.enough && (x.bits&y.bits)===y.bits)))
        throw Error("Redundant alternative for "+choices);
      if(!headline.textContent.includes(" "+expected+". ")||
         headline.textContent.includes("depends")!==(status.size===2)||
         headline.textContent.includes("threshold met")!==(status.size===1&&status.has(true))||
         members.textContent.includes("Enough if")!==(status.size===2)||
         flats.some((f,j)=>f.querySelector("small").textContent!==(completions.every(r=>r[j])?"Counts":
              completions.some(r=>r[j])?"Unclear":"Does not count"))||
         invites.textContent!==(failed.length?failed.join(" "):choices.includes(2)
           ?"Invitations in time for everyone who needed one.":"No invitations needed on these facts."))
        throw Error("Missing evidence "+choices+" gave "+root.querySelector("[role=status]").textContent);
      total++;
    }
    return total;
  });
  assert.equal(uncertain,671);
  assert.deepEqual(await result.getByRole("listitem").allTextContents(),[
    "Enough if A and D are members.",
    "Enough if A, B and C are members.",
    "Too few if A is not a member.",
    "Too few if neither B nor D is a member.",
    "Too few if neither C nor D is a member."
  ]);
  const selects=figure.getByRole("combobox");
  for(const index of [1,2,3])await selects.nth(index).selectOption("member");
  await contains(result,"The possible counts are 2 or 4.");
  await contains(result,"Enough if A is a member.");
  const reset=figure.getByRole("button",{name:"Restore the example"});
  await reset.focus();
  await page.keyboard.press("Space");
  await tick(page);
  await contains(result,"One more needed.");
  await contains(result,"Invitations in time");
  assert.equal(await third.inputValue(),"agreed");
  await page.setViewportSize({width:320,height:720});
  assert(await figure.evaluate(el=>el.scrollWidth<=el.clientWidth+1));
  return checked+uncertain;
}

async function van(page) {
  const notes=load("note-destinations").rows, proof=load("matched-pairs");
  await visit(page,"van#try-the-four-notes");
  const board=page.locator("#try-the-four-notes"), status=board.locator('[role="status"]');
  await contains(status,"2 of the 24 arrangements pass");
  const checks=board.locator('input');
  const perm=await board.locator(".van-strings line").evaluateAll(lines=>lines.map(line=>line.getAttribute("y1")));
  assert.deepEqual(perm,proof.examples.map(r=>String(50+"abcd".indexOf(r.paths[0])*100)));
  await checks.nth(2).press("Space");
  await contains(status,"One selected note differs.");
  await contains(status,"Only one arrangement passes.");
  await board.getByRole("button",{name:"Printed references"}).click();
  await contains(status,"All selected notes match.");
  const results=await board.evaluate(root=>{
    const boxes=Array.from(root.querySelectorAll("input"));
    const hits=Array.from(root.querySelectorAll(".van-survive i"));
    const output=[];
    for(let i=0;i<24;i++){
      const letter=Array.from(root.querySelectorAll(".van-strings line"),
        node=>"abcd"[(Number(node.getAttribute("y2"))-50)/100]).join("");
      const groups=[];
      for(let m=0;m<16;m++){
        boxes.forEach((box,i)=>{box.checked=Boolean((1<<i)&m);});
        boxes[0].dispatchEvent(new Event("change",{bubbles:true}));
        groups.push([hits.filter(t=>t.classList.contains("passes")).length,
          hits[i].classList.contains("current"), hits[i].classList.contains("passes"),
          root.querySelectorAll(".caught").length]);
      }
      output.push([letter,groups]);
      root.querySelector("[data-next]").click();
    }
    return output;
  });
  const letters="abcd", arrangements=new Set();
  const tally=Array(5).fill(0);
  for(const [lettersSeen,groups] of results) {
    assert.equal([...lettersSeen].sort().join(""),letters);
    arrangements.add(lettersSeen);
    for(const [i,group] of groups.entries()) {
      const selected=[0,1,2,3].filter(n=>(i>>n)&1);
      const wrong=selected.filter(n=>lettersSeen[n]!==letters[n]).length;
      assert.deepEqual(group,[[24,6,2,1,1][selected.length],true,!wrong,wrong]);
      if(i===15) tally[4-wrong]++;
    }
  }
  assert.equal(arrangements.size,24);
  assert.deepEqual(tally,Object.values(proof.grid.aligned_among_complete));
  await board.getByRole("button",{name:"Links on the page"}).click();
  await contains(status,"2 selected notes differ.");
  const rendered=await page.locator(".van-note").evaluateAll(nodes=>Object.fromEntries(nodes.map(n=>[
    n.id,[...Array.from(n.querySelectorAll("a"),a=>a.dataset.pinpoint||a.href),...Array.from(n.querySelectorAll("dd"),d=>d.textContent)]
  ])));
  assert.deepEqual(rendered,Object.fromEntries(notes.map(r=>["note-"+r.note,[r.host,r.enacted.url,r.path,r.final]])));
  const note=notes.find(r=>r.response===404);
  await visit(page,"van#note-"+note.note);
  await contains(page.locator(".van-note[open]"),"returned 404");
  return {arrangements:results.length,checks:results.length*16,notes:notes.length};
}

async function warnings(page) {
  const all=load("display-dates").records;
  assert.equal(all.length,842);
  const bodies=all.filter(r=>r.html.body==="letters");
  assert.equal(bodies.length,320);
  await visit(page,"intervals#keep-the-warning");
  const figure=page.locator("#keep-the-warning"), inputs=figure.locator("input");
  const summary=figure.locator('[role="status"]');
  const fields=["warnings","qualification","timeline"];
  function flags(page){return fields.map(k=>Number(page.html[k].length>0)).join("");}
  const cases=await figure.locator(".copy-pattern").evaluateAll(nodes=>nodes.map(n=>({
    url:n.querySelector("a").href, values:Array.from(n.querySelectorAll("dd"),d=>d.textContent),
    count:Number(n.dataset.count), flags:n.dataset.flags,
  })));
  assert.equal(cases.length,5);
  for(const item of cases){
    const row=bodies.find(r=>r.url===item.url);
    assert.equal(flags(row),item.flags);
    assert.equal(bodies.filter(r=>flags(r)===item.flags).length,item.count);
    assert.deepEqual(item.values,fields.flatMap(k=>row.html[k]).filter(Boolean));
  }
  const observed={};
  for(const [mask,change] of [[1,-1],[3,1],[7,2],[6,0],[4,1],[5,0],[1,2],[0,0],[2,1]]){
    if(change>=0) await inputs.nth(change).press("Space");
    const expected=bodies.filter(r=>fields.some((k,i)=>(mask&(1<<i))&&r.html[k].length)).length;
    await contains(summary,expected+" of 320 pages");
    observed[mask]=expected;
    const source=await figure.locator(".copy-pattern:not(.lost)").evaluateAll(ns=>ns.map(n=>n.dataset.flags));
    assert.deepEqual(source,cases.filter(c=>fields.some((k,i)=>(mask&(1<<i))&&c.flags[i]==="1")).map(c=>c.flags));
  }
  assert.deepEqual(Object.values(observed),[0,280,295,295,317,319,320,320]);
  await figure.locator('[data-flags="001"] summary').click();
  await contains(figure.locator('[data-flags="001"] dd'),"31/05/2016");
  return observed;
}

async function reports(page) {
  const audit=load("report-index").dictionary.main;
  await visit(page,"reports#eight-conflicts");
  const groups=page.locator(".report-pair");
  assert.equal(await groups.count(),8);
  const board=page.locator("#eight-conflicts");
  const citations=await board.locator(".pair-line").evaluateAll(rows=>Object.fromEntries(rows.map(row=>[
    row.dataset.id,[row.dataset.value,row.querySelector("a").href]
  ])));
  const records=fs.readFileSync(path.join(site,"downloads","report-entries.tsv"),"utf8").trim().split("\n");
  const columns=records.shift().split("\t");
  const expected=Object.fromEntries(records.map(r=>r.split("\t")).filter(r=>r[0] in citations).map(row=>{
    const field=name=>row[columns.indexOf(name)];
    return [row[0],[field("neutral"),field("report"),field("pdf")+"#page="+field("page")]];
  }));
  assert.equal(Object.keys(expected).length,21);
  for(const [id,[answer,href]] of Object.entries(citations)){
    assert(expected[id].slice(0,2).includes(answer));
    assert.equal(href,expected[id][2]);
  }
  const start=board.locator('[role="status"]');
  await contains(start,"3 groups still have two answers.");
  await page.locator('#pair-agbaje input').first().press("ArrowDown");
  await contains(page.locator("#pair-agbaje .pair-result"),"The index now gives [2010] UKSC 13.");
  await board.locator("[data-solve]").click();
  await contains(start,"All eight groups give one answer.");
  const combinations=await board.evaluate(node=>{
    const pairs=Array.from(node.querySelectorAll(".report-pair"),row=>Array.from(row.querySelectorAll("input")));
    const results=[];
    for(let i=0;i<2**pairs.length;i++){
      const selected=pairs.map((p,j)=>p[(i>>j)&1]);
      selected.forEach(box=>box.checked=true);
      selected[0].dispatchEvent(new Event("change",{bubbles:true}));
      const drop=selected.map(el=>el.value).sort();
      results.push({drop,ok:node.querySelectorAll(".pair-differs").length===0});
    }
    return results;
  });
  assert.equal(combinations.length,audit.tested);
  for(const {drop,ok} of combinations){
    assert.equal(ok,audit.edges.every(([a,b])=>drop.includes(a)||drop.includes(b)));
  }
  assert.deepEqual(combinations.filter(r=>r.ok).map(r=>r.drop.join()).sort(),audit.choices.map(x=>x.join()).sort());
  await board.locator("[data-reset]").click();
  await contains(start,"3 groups still have two answers.");
  await visit(page,"reports#pair-kent");
  await contains(page.locator("#pair-kent[open] .pair-reading"),"216");
  return {rows:Object.keys(citations).length,assignments:combinations.length};
}

async function ranges(page) {
  const data=JSON.parse(require("node:zlib").gunzipSync(fs.readFileSync(path.join(site,"downloads","amending-words.json.gz"))));
  await visit(page,"ranges#and-or-to");
  const example=page.locator("#and-or-to");
  const members=await example.locator(".scope-member:not(.outside)").evaluateAll(nodes=>nodes.map(n=>n.hash.slice(1)));
  const keys=["section-62-1","section-105-1"];
  assert.deepEqual(members,keys.flatMap(source=>data.directions.find(r=>r.edition==="ukpga/2025/26/enacted"&&r.source===source).members));
  await example.locator(".outside").click();
  await page.waitForURL("**/act-ukpga-26.html#section-62-3");
  await contains(page.locator("#section-62-3").locator(".."),"as if made under paragraph 3A");
  await visit(page,"ranges#short-references");
  const links=await page.locator(".scope-links ol a").evaluateAll(nodes=>nodes.map(n=>[
    n.getAttribute("href"),n.querySelector("strong").textContent,n.closest("details").classList.contains("disagrees")
  ]));
  const inputs=data.sections.flatMap(section=>section.members.flatMap(m=>m.links.filter(x=>x.role==="instruction").map(x=>{
    const file="act-ukpga-"+section.edition.split("/")[2];
    return {...x,file};
  })));
  assert.equal(links.length,87);
  assert.deepEqual(links.sort(),inputs.map(x=>[x.file+".html#out-"+x.index,x.label,!x.agrees]).sort());
  assert.equal(links.filter(r=>r[2]).length,8);
  for(const file of new Set(inputs.map(x=>x.file))){
    const wanted=inputs.filter(x=>x.file===file);
    await visit(page,file+"#out-"+wanted[0].index);
    const observed=await page.evaluate(rows=>rows.map(n=>{
      const a=document.querySelector("#out-"+n);
      return [a.textContent.replace(/\s+/g," ").trim(),a.href];
    }),wanted.map(row=>row.index));
    assert.deepEqual(observed,wanted.map(row=>[row.label,row.href]));
  }
  return {links:links.length,amendments:members.length};
}

async function notices(page) {
  const data=load("notices"), edits=data.contrasts.examples;
  await visit(page,"notices#compare-five");
  const box=page.locator("#compare-five");
  const change=box.locator('[value="trial"]');
  for(const [mode,expected] of [["original",[]],["trial",[1,2,11,16,17]],["checked",[16,17]]]){
    if(mode==="trial") await change.check();
    if(mode==="checked") await change.press("ArrowDown");
    const text=await box.locator("blockquote").allInnerTexts();
    assert.deepEqual(text,edits.map(row=>{
      const [edit]=row.replacements;
      let words=row.later_words;
      if(expected.includes(row.ordinal)) words=words.replace(edit.old,edit.new);
      if(row.ordinal===11) words=words.split(";")[0]+" …";
      return words.replace(/ +([,;])/g,"$1");
    }));
    assert.equal(await box.locator(".notice-verdict:visible").count(),mode==="checked"?3:0);
    assert.equal(await box.locator(".instead:visible").count(),mode==="checked"?1:0);
  }
  await box.locator("a[href$='#notice-11']").click();
  await page.waitForURL("**/notices-register.html#notice-11");
  assert(await page.locator("#reading-11[open]").isVisible());
  await contains(page.locator("#reading-11 .notice-lead"),"49C(12)");
  assert.equal(await page.locator(".notice-card").count(),data.summary.notices);
  assert.equal(await visible(page,"register"),data.readings.length);
  const cells=await page.locator(".notice-card").evaluateAll(cards=>cards.map(card=>[
    card.id,card.querySelector("code").textContent,...Array.from(card.querySelectorAll(".notice-addresses a"),a=>a.href)
  ]));
  assert.deepEqual(cells,data.notices.map(n=>["notice-"+n.ordinal,n.id,n.url,n.earlier_xml_url,n.xml_url]));
  const evidence=await page.locator(".notice-sources").evaluateAll(uls=>uls.map(ul=>
    Array.from(ul.querySelectorAll("a"),a=>[a.textContent,a.href])));
  assert.deepEqual(evidence,data.readings.map(g=>g.sources.map(s=>[s.label,s.url])));
  await page.locator('select[name="entry"]').selectOption("both");
  assert.equal(await visible(page,"register"),1);
  await page.locator("#reading-8 summary").click();
  await contains(page.locator("#notice-8"),"6 April 2014");
  await contains(page.locator("#notice-8"),"Prospective");
  await page.locator('#reading-8 a[href="#notice-9"]').click();
  await page.waitForFunction(()=>document.activeElement.id==="notice-9");
  assert(await page.locator("#notice-9").isVisible());
  assert.equal(new URL(page.url()).hash,"#notice-9");
  assert.equal(await page.locator("#notice-9 h3").evaluate(h=>h.getBoundingClientRect().top>=0 && h.getBoundingClientRect().bottom<innerHeight),true);
  assert.equal(await page.locator('select[name="entry"]').inputValue(),"");
  await page.locator('select[name="text"]').selectOption("changed");
  assert.equal(await visible(page,"register"),3);
  return {readings:evidence.length,notices:cells.length,sources:evidence.flat().length};
}

async function languageReports(page) {
  await visit(page,"twentyfive");
  const panel=page.locator("#language-reports");
  await panel.locator("summary").press("Enter");
  const rows=panel.locator("tbody tr");
  assert.equal(await rows.count(),23);
  const outlier=rows.filter({hasText:"[26]"});
  assert.equal(await outlier.count(),1);
  await contains(outlier.locator("th"),"Swedish");
  await contains(outlier.locator("strong"),"[26]");
  assert.equal(await rows.filter({hasText:"[25]"}).count(),22);
  assert.equal(await panel.locator('a[href$="#point30"]').count(),23);
  const links=await panel.locator('a[href*="#page="]').evaluateAll(anchors=>anchors.map(a=>a.href));
  assert.equal(links.length,46);
  assert(links.every(url=>url.startsWith("https://publications.europa.eu/resource/cellar/")));
  await panel.locator("summary").press("Space");
  assert(await rows.first().isHidden());
  return {editions:23,links:links.length};
}

async function fieldwork(page) {
  await visit(page,"fieldwork#nine-possibilities");
  const figure=page.locator("#nine-possibilities");
  const switches=figure.locator("input");
  assert.deepEqual(await switches.evaluateAll(xs=>xs.map(x=>x.name)),["ordinary","consistent","W1","W2","W3","W4"]);
  const expected=[0,0,2,0,2,2,6,2,2], answers=["No","No","No","No","Yes","Yes","No","Yes","Yes"];
  // Walk the complete cube by changing one box at a time. Independent count:
  // cash below and fifth above forces the first row to 'no' under the extra
  // assumption. Cash above and fifth below forces the first column to 'no'.
  for(let i=0,previous=0;i<64;i++) {
    const state=i^(i>>1);
    if(i) await switches.nth(Math.log2(previous^state)).click();
    previous=state;
    const counts=[...expected];
    if(state&1)counts[4]=0;
    for(const [bit,cell] of [[4,0],[8,1],[16,3],[32,4]]) if(state&bit) counts[cell]++;
    const checked=counts.filter(Boolean).length;
    const ordered=Boolean(state&2);
    const fits=ordered?(counts[4]?1:2):2**(9-checked);
    await contains(figure.locator("[role=status]"),checked+" of 9 combinations tested. "+fits+" of "+(ordered?20:512)+" rules");
    assert.deepEqual(await figure.locator("td").evaluateAll(cells=>cells.map(td=>[
      td.querySelector("strong").textContent,td.querySelector("span").textContent,td.className
    ])),counts.map((n,index)=>n?[answers[index],n+(n===1?" test":" tests"),""]:
      ordered&&index!==4?["No","Inferred","inferred"]:["Open","0 tests","untried"]));
  }
  await figure.locator("button").click();
  assert.equal(await figure.locator("input:checked").count(),0);
  await contains(figure.locator("[role=status]"),"8 of 512 rules fit");
  const series=figure.locator("[name=series]");
  await switches.nth(2).click();
  await series.selectOption("revised");
  assert(await figure.locator("fieldset").isHidden());
  await contains(figure.locator("[role=status]"),"9 of 9 combinations tested. 1 of 512");
  for(const plain of [false,true]) {
    if(plain)await switches.nth(0).check();
    const counts=[1,1,1,1,1,1,2,1,plain?2:4];
    assert.deepEqual(await figure.locator("td span").allTextContents(),counts.map(n=>n+(n===1?" test":" tests")));
    await switches.nth(1).check();
    await contains(figure.locator("[role=status]"),"1 of 20");
    await switches.nth(1).uncheck();
  }
  await series.selectOption("original");
  assert(await switches.nth(2).isChecked());
  await contains(figure.locator("[role=status]"),"6 of 9 combinations tested. 8 of 512");
  await series.selectOption("revised");
  await figure.locator("button").click();
  assert.equal(await series.inputValue(),"original");
  assert.equal(await figure.locator("input:checked").count(),0);
  await contains(figure.locator("[role=status]"),"8 of 512");
  return {combinations:64,revised:4};
}

async function withoutJS(browser,errors) {
  const page=await reader(browser,errors,{javaScriptEnabled:false,viewport:{width:390,height:844}});
  try {
    await visit(page,"index");
    assert(await page.locator("#main-nav").isVisible());
    assert.equal(await page.locator(".search-link").getAttribute("href"),"search.html");
    await visit(page,"atlas-ukpga-1988-50");
    await page.locator("#to-ukpga-1996-18 summary").first().click();
    const note=page.locator("#to-ukpga-1996-18 .former-tag a");
    assert(await note.isVisible());
    assert((await note.getAttribute("href")).endsWith("/1998-10-31"));
    await visit(page,"search");
    assert(await page.locator("#directory").isVisible());
    assert(await page.locator(".full-search").isHidden());
    await visit(page,"management#five-flats");
    assert(await page.locator("#five-flats form").isHidden());
    assert.equal(await page.locator("#five-flats .credited").count(),2);
    await contains(page.locator("#five-flats [role=status]"),"2 of 5 flats count. One more needed.");
    await visit(page,"capacity#which-flats");
    assert.equal(await page.locator(".capacity form").count(),3);
    assert.equal(await page.locator(".capacity form:visible").count(),0);
    assert.equal(await page.locator("#which-flats .uncertain").count(),2);
    await contains(page.locator("#which-flats [data-count]"),"2 or 4 flats can count.");
    await contains(page.locator("#invitation-dates [role=status]"),"given 14 days before the claim");
    await contains(page.locator("#default-dates [role=status]"),"Too early.");
    await languageReports(page);
    await visit(page,"fieldwork#nine-possibilities");
    assert.equal(await page.locator(".field-cases td.untried").count(),3);
    await contains(page.locator(".field-count"),"8 of 512");
    assert.equal(await page.locator(".field-cases input:visible").count(),0);
    await visit(page,"notices#compare-five");
    assert.equal(await page.locator("#compare-five input:visible").count(),0);
    assert.equal(await page.locator("#compare-five .instead:visible").count(),5);
    assert.equal(await page.locator("#compare-five .notice-verdict:visible").count(),3);
    await visit(page,"notices-register");
    await page.locator("#reading-8 summary").click();
    assert(await page.locator("#notice-8").isVisible());
    await visit(page,"reports#eight-conflicts");
    assert.equal(await page.locator("#eight-conflicts input:visible").count(),0);
    assert.equal(await page.locator("#eight-conflicts a[href*='#page=']").count(),28);
    await page.locator("#pair-squire summary").click();
    await contains(page.locator("#pair-squire[open] .pair-reading"),"835");
    await visit(page,"intervals#keep-the-warning");
    assert.equal(await page.locator("#keep-the-warning input:visible").count(),0);
    assert.equal(await page.locator(".copy-pattern").count(),5);
    await page.locator('.copy-pattern[data-flags="010"] summary').click();
    await contains(page.locator(".copy-pattern[open] dd"),"not valid for this point in time.");
    await visit(page,"van#try-the-four-notes");
    assert.equal(await page.locator("#try-the-four-notes :is(input,button):visible").count(),0);
    assert.equal(await page.locator(".van-strings g.different").count(),2);
    assert.equal(await page.locator(".van-note").count(),35);
    await page.locator(".van-note summary").first().click();
    assert.equal(await page.locator(".van-note[open] blockquote:visible").count(),2);
    await visit(page,"followup#possible-returns");
    const returns=page.locator("#possible-returns");
    assert(await returns.locator(".return-presets").isHidden());
    await contains(returns.locator('[data-series="broad"] [data-change]'),"+2.25");
    await returns.locator("summary").click();
    assert.equal(await returns.locator("tbody tr:visible").count(),12);
    await visit(page,"directions");
    assert.equal(await visible(page,"directions-list"),1378);
    await page.locator("#dir-25-17-20-1>summary").click();
    assert(await page.locator("#dir-25-17-20-1 .dir-docs").isVisible());
    await visit(page,"assent#uncover");
    assert(await page.locator("#uncover fieldset").isHidden());
    assert.equal(await page.locator(".join-options tbody tr:visible").count(),4);
    await page.locator("#opinion-allowance summary").click();
    assert.deepEqual(await page.locator("#opinion-allowance .changed:visible").allTextContents(),["Silent","Inferred"]);
    await visit(page,"contribution#try-the-dates");
    assert(await page.locator(".contribution-controls").isHidden());
    assert.equal(await page.locator("[data-day]:visible").count(),3);
    await contains(page.locator("#try-the-dates"),"the first two rows lose theirs");
    await visit(page,"paragraphs");
    assert(await page.locator("#lookup").isHidden());
    assert.equal(await page.locator(".para-book").count(),130);
    assert.equal(await page.locator(".para-list>.para-pages>a").count(),4914);
    await page.locator("#book-2024-36 summary").click();
    assert.equal(await page.locator("#appendix .para-pages a:visible").count(),33);
    await visit(page,"editions");
    await page.locator("#variant-2025-8-23 summary").click();
    assert(await page.locator("#variant-2025-8-23 .variant-body").isVisible());
    await visit(page,"proof-library");
    assert(await page.locator(".proof-lookup").isHidden());
    assert.equal(await page.locator(".proof-study").count(),34);
    assert.equal(await page.locator(".proof-set li").count(),374);
    await page.locator("#review .proof-set>summary").click();
    await page.locator("#lexfold-review-bothequalities summary").click();
    assert(await page.locator("#lexfold-review-bothequalities code").isVisible());
    for(const [name,selector,count] of [["readings","#assessments",130],["decisions","#judgments",130],["hearing-dates","#judgment-pairs",92],["implementation","#directions",76],
        ["annotations","#marks",112],["pointers","#texts",67],["pointers","#findings",54],["quotations","#marks",140],["lists","#marks",158],["catalogue","#catalogue",35]]) {
      await visit(page,name);
      assert.equal(await page.locator(selector+">[data-item]:not([hidden])").count(),count);
      if(name!=="catalogue") {
        const item=page.locator(selector+">details").last();
        await item.locator(":scope>summary").first().click();
        assert(await item.evaluate(e=>e.open));
      }
    }
    await addresses(page);
    await safeguards(page);
    await visit(page,"act-ukpga-32#ref-15");
    await page.locator("#ref-15").click();
    assert(page.url().endsWith("#p00166"));
    const restored=page.locator("#p00166:target");
    assert.equal(await restored.getAttribute("data-restored"),"2");
    await contains(restored.locator(".."),"Seizure and");
    assert(await restored.evaluate(n=>n.getBoundingClientRect().bottom>0 && n.getBoundingClientRect().top<innerHeight));
    await checkMark(page);
    await visit(page,"act-ukpga-11");
    await page.locator('.act-head a.warning-link').click();
    assert(page.url().endsWith("#outward-notes"));
    await page.locator('#note-out-5 a[href="#out-5"]').click();
    assert(page.url().endsWith("#out-5"));
    assert.equal(await page.locator("#out-5").getAttribute("aria-describedby"),"note-out-5");
    await checkMark(page);
    await visit(page,"calendar");
    assert(await page.locator(".day-fallback").isVisible());
    await visit(page,"certificates");
    assert.equal(await page.locator(".expiry-result:visible").count(),4);
    assert.equal(await page.locator(".certificate-case>summary:visible").count(),18);
    await page.locator('[data-option="preserved-but-lost"] summary').click();
    await contains(page.locator('[data-option="preserved-but-lost"] .filing-why:visible'),"subsection (5)");
    await visit(page,"conversion");
    assert.equal(await page.locator(".film-interview:visible").count(),0);
    assert.equal(await page.locator(".film-files tbody tr:visible").count(),18);
    await contains(page.locator('[data-result="1"]'),"A, C, D");
    await visit(page,"filing");
    assert.equal(await page.locator(".try-filing:visible").count(),0);
    assert.equal(await page.locator("#five-checks tbody tr:visible").count(),5);
    await page.locator(".filing-dates summary").click();
    assert.equal(await page.locator(".filing-dates h3:visible").count(),6);
    for(const [name,key,count,value] of [["switch","negative",6,"−£200,000"],["totals","011",8,"£400,000"]]) {
      await visit(page,name);
      assert.equal(await page.locator(".tax-item>summary:visible").count(),count);
      assert.equal(await page.locator(".tax-control:visible").count(),0);
      const item=page.locator('.tax-item[data-value="'+key+'"]');
      await item.locator("summary").first().click();
      await contains(item.locator(".tax-answer:visible"),value);
    }
    await sharedLetter(page);
    await twoDepartures(page);
    await allowanceLists(page);
    await visit(page,"shared");
    assert.equal(await page.locator("#marks summary:visible").count(),23);
    await page.locator("#rule-73-3-8 summary").click();
    await contains(page.locator("#rule-73-3-8 blockquote:visible").last(),"permission");
    await depositRoutes(page);
    await scheduleRoute(page);
    await page.locator('input[value="part"]').check();
    await contains(page.locator(".journey:visible"),"Plain text");
    await visit(page,"rules");
    assert.equal(await page.locator(".experiment:not([hidden])").count(),0);
    await contains(page.locator("main"),"Exactly on both boundaries");
  } finally {
    await page.context().close();
  }
}

async function main() {
  const errors=[];
  const browser=await launch(engine);
  const out={engine,version:browser.version(),passed:{},errors};
  try {
    for(const test of [navigation,sourceNotes,searchIndex,filters,fragments,printState,arithmetic,expenditure,certificates,filmWindow,proofLibrary,sharedLetter,twoDepartures,definitionRecords,sharedAddresses,days,cases,unpaired,schedules,safeguards,readingDesk,hearingDates,history,secondCopy,paths,datedAtlas,pairedCases,openingChoices,pageFinder,contribution,directions,languageReports,possibleReturns,assent,holdings,capacity,van,warnings,reports,ranges,notices,fieldwork,withoutJS]) {
      if(process.env.LEXFOLD_TESTS && !process.env.LEXFOLD_TESTS.split(",").includes(test.name))continue;
      const page=await reader(browser,errors,[days,hearingDates].includes(test)?{timezoneId:"America/Los_Angeles"}:{});
      try {
        const result=test===withoutJS?await test(browser,errors):await test(page);
        out.passed[test.name]=result??true;
        console.error(engine,"passed",test.name);
      } catch(e) {
        errors.push([test.name,e.message.slice(0,420),e.stack.split("\n").find(t=>t.includes("browser.cjs:"))]);
        console.error(engine,"failed",test.name,e.message.slice(0,220));
      } finally {await page.context().close();}
    }
    report(out);
  } finally {await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
