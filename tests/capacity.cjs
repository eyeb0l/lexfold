/* Replay the evidence exercise in a browser. The expected holdings here
   come from the fifteen worked examples, independently of their JSON. */
"use strict";
const {assert,visit}=require("./browser-kit.cjs");

async function capacity(page) {
  await visit(page,"capacity#which-flats");
  const root=page.locator("#which-flats");
  const select=root.locator('[name="arrangement"]');
  const totals=root.locator("[data-count]");
  assert.equal(await totals.textContent(),"2 or 4 flats can count.");
  await root.locator('[name="A/L2"]').selectOption("?");
  assert.equal(await totals.textContent(),"2, 3 or 4 flats can count.");
  await root.locator('[name="A"]').selectOption("yes");
  assert.equal(await totals.textContent(),"3 or 4 flats can count.");
  assert(await root.locator("[data-follow]").isHidden());
  await select.selectOption("overlap");
  await root.locator("summary").click();
  assert.deepEqual(await root.locator("[data-pass] li").allTextContents(),["A for flat 2"]);
  await root.locator('[name="C"]').selectOption("no");
  assert.equal(await totals.textContent(),"2 flats count.");
  await root.getByRole("button").click();
  assert.equal(await select.inputValue(),"overlap");
  assert.equal(await totals.textContent(),"2 or 3 flats can count.");
  assert(await root.locator("[data-follow] li").first().isHidden());

  const data=await root.evaluate(root=>{
    const examples={
      leases:["A+A/L1","A+A/L2","B+C","D",""],
      demise:["A","A","B+C","D",""],
      jointdemise:["A+B+B/L1/1","A+B+B/L1/2","C","D",""],
      short:["A","A","A","D",""],
      long:["A","A","B","D",""],
      pair:["A+B+A/L1+B/L1","A+B+A/L2+B/L2","C","D",""],
      overlap:["A+B+A/L1","A+C+A/L2","D","E",""],
      solo:["A+A/L1","A+C+A/L2","B","D",""],
      company:["X Ltd","X Ltd","A","D",""],
      two:["A+B","C"],
      three:["A+B","C",""],
      station:["A","A","B+C"],
      portfolios:["A","A","A","B"],
      fairfield:Array(12).fill("A"),
      building:["A","A","B","",""]
    };
    const read=key=>root.querySelector("[data-"+key+"]");
    const control=root.querySelector("form").elements.arrangement;
    const event=()=>new Event("change",{bubbles:true});
    let records=0,dependent=0,completions=0,pass=0,fail=0,holes=0;
    if(control.length!==Object.keys(examples).length)throw Error("Example list");
    for(const [k,conditions] of Object.entries(examples)){
      control.value=k;
      control.dispatchEvent(event());
      const fields=[...root.querySelectorAll("fieldset select")];
      const flats=[...root.querySelectorAll(".counted-flats>div")];
      const answers=fields.map(f=>f.name);
      const groups=conditions.map(c=>c?c.split("+"):[]);
      const q=conditions.filter(Boolean).length;
      const m=q===2?2:Math.ceil(groups.length/2);
      const bit=name=>1<<answers.indexOf(name);
      const masks=groups.map(names=>names.reduce((a,name)=>a|bit(name),0));
      const maximum=2**answers.length-1;
      const names=answers.map(name=>{
        if(!name.includes("/"))return name+"’s membership";
        const row=groups.findIndex(g=>g.includes(name));
        if(groups.filter(g=>g.includes(name)).length!==1)throw Error("Scope label "+name);
        return name.split("/")[0]+" for flat "+(row+1);
      });
      const expect=(ok,what)=>{if(!ok)throw Error([k,fields.map(f=>f.value),what].join(" "))};
      expect(groups.flat().every(t=>answers.includes(t))&&answers.every(t=>groups.flat().includes(t)),"answers");
      expect(flats.length===groups.length&&read("coverage").hidden===!answers.some(t=>t.includes("/")),"layout");
      expect(read("building").textContent.includes(q+" of "+groups.length+" flats")&&
        read("building").classList.contains("shortfall")===(k==="building"),"building");
      // Precompute complete answers and restrict them to the evidence seen
      // in the controls. The browser code enumerates just the unknown bits.
      const complete=Array.from({length:maximum+1},(_,i)=>{
        const credit=masks.map(mask=>mask!==0&&(i&mask)===mask);
        const n=credit.filter(Boolean).length;
        return {i,n,credit,win:n>=m};
      });
      for(let j=0;j<3**fields.length;j++){
        let yes=0,no=0;
        fields.forEach((field,h)=>{
          const value=Math.floor(j/3**h)%3;
          field.value=["no","yes","?"][value];
          if(value===0)no|=1<<h;
          if(value===1)yes|=1<<h;
        });
        fields[0].dispatchEvent(event());
        const pool=complete.filter(({i})=>(i&yes)===yes&&(i&no)===0);
        const counts=[...new Set(pool.map(x=>x.n))].sort((a,b)=>a-b);
        const unknown=counts[0]<m&&counts.at(-1)>=m;
        const result=read("count").textContent;
        const threshold=read("threshold").textContent;
        expect(result.match(/\d+/g).join()===counts.join(),result);
        expect(threshold.startsWith(q===2?"Section 79(4) requires both holdings.":"Section 79(5) requires "+m+".")&&
          threshold.includes(unknown?"depends on":counts[0]>=m?"threshold is met":"falls short")&&
          read("follow").hidden!==unknown,threshold);
        expect(threshold.includes("building still fails")===(k==="building"),"section 72");
        const alt=["short","station","portfolios","building"].includes(k);
        const second=read("alternative");
        expect(second.hidden!==alt&&(!alt||second.textContent.includes(no?"test fails":yes===maximum?"Both have joined":"uncertain")),"two groups");
        flats.forEach((flat,index)=>{
          const some=pool.some(row=>row.credit[index]),every=pool.every(row=>row.credit[index]);
          expect(flat.classList.contains("credited")===every&&flat.classList.contains("uncertain")===(some!==every)
            &&flat.querySelector("small").textContent===(every?"Counts":some?"Unclear":"Does not count"),"flat "+(index+1));
        });
        // A sufficient set is minimal precisely when undoing any one of
        // its answers changes the verdict in the least favourable completion.
        function evidence(win){
          const side=win?"pass":"fail";
          const wanted=[];
          if(unknown)for(const {i,win:w} of pool){
            if(win!==w)continue;
            const fix=(win?i:~i)&~(yes|no)&maximum;
            const need=answers.flatMap((_,n)=>fix&(1<<n)?[n]:[]);
            if(need.every(n=>complete[i^(1<<n)].win!==win)){
              const terms=need.map(n=>names[n]);
              wanted.push(terms.length===1?terms[0]:terms.slice(0,-1).join(", ")+" and "+terms.at(-1));
            }
          }
          const actual=[...read(side).children].map(e=>e.textContent);
          expect(JSON.stringify(actual.sort())===JSON.stringify(wanted.sort()),side+" evidence");
          return wanted.length;
        }
        pass+=evidence(true);fail+=evidence(false);
        completions+=pool.length;records++;dependent+=unknown;holes+=counts.at(-1)-counts[0]+1>counts.length;
      }
    }
    return {records,dependent,completions,pass,fail,holes};
  });
  assert.deepEqual(data,{records:11181,dependent:2407,completions:94836,pass:3231,fail:7320,holes:79});
  return {...data,...await periods(page)};
}

async function periods(page) {
  const wave=page.locator("#invitation-dates");
  const outcome=wave.getByRole("status");
  const initial=await outcome.innerText();
  assert(initial.includes("2 of 5")&&initial.includes("invite D.")&&initial.includes("14 days"));
  const check=value=>wave.locator('input[value="'+value+'"]').check();
  await check("late");
  await wave.locator("[name=d]").selectOption("none");
  assert((await outcome.innerText()).includes("3 of 5"));
  assert((await outcome.innerText()).includes("Missing invitation for D."));
  // A real click exercises the order of the default action and reset handler.
  await wave.getByRole("button").click();
  await page.waitForFunction(before=>document.querySelector('#invitation-dates [role=status]').innerText===before,initial);
  assert(await wave.locator("input[value=pending]").isChecked());
  assert.equal(await wave.locator("[name=d]").inputValue(),"first");
  const trials=await wave.evaluate(root=>{
    const {history,c,d}=root.querySelector("form").elements;
    const since={earlier:15,first:14,second:13,none:null};
    let n=0;
    for(const radio of history)for(const ci of c.options)for(const di of d.options){
      const h=radio.value;
      radio.checked=true;c.value=ci.value;d.value=di.value;
      c.dispatchEvent(new Event("change",{bubbles:true}));
      const expect=(ok,where)=>{if(!ok)throw Error([h,c.value,d.value,where].join(" "))};
      const joined=["entered","late","member","subscriber"].includes(h);
      const outset=["promised","late","after","only"].includes(h);
      const owed=["only","after"].includes(h),other=d.value!=="exemption";
      const result=root.querySelector("[data-membership]").textContent;
      const first=root.querySelector("[data-at-start]").textContent;
      const last=root.querySelector("[data-at-claim]").textContent;
      const list=(one,two)=>one&&two?"C and D":one?"C":two?"D":"";
      expect(result.startsWith(joined?"3 of 5":"2 of 5"),result);
      expect(first.includes(outset||other?"invite "+list(outset,other)+".":"Nobody needs"),first);
      expect(first.includes("By the claim date")===(outset&&!owed),first);
      expect(last.includes(owed||other?"check "+list(owed,other)+".":"No invitation period"),last);
      const absent=list(owed&&c.value==="none",other&&d.value==="none");
      const late=list(owed&&c.value==="second",other&&d.value==="second");
      expect(last.includes("Missing invitation")===Boolean(absent)&&(!absent||last.includes("Missing invitation for "+absent+".")),last);
      expect(last.includes("Too short")===Boolean(late)&&(!late||last.includes("Only 13 days for "+late+".")),last);
      const met=(owed||other)&&!absent&&!late;
      expect(last.includes("Interval met.")===met,last);
      if(met)expect(last.includes(Math.min(owed?since[c.value]:Infinity,other?since[d.value]:Infinity)+" days before"),last);
      n++;
    }
    return n;
  });
  assert.equal(trials,160);
  const repair=page.locator("#default-dates");
  const checks={thirteen:["13 days","Too early"],fourteen:["14 days","Too early"],
    fifteen:["15 days","may still refuse"],done:["15 days","already been put right"],
    absent:["No prior demand","has not started"],interest:["15 days","no interest"]};
  assert.equal(await repair.locator("select").inputValue(),"fourteen");
  for(const [value,parts] of Object.entries(checks)){
    await repair.locator("select").selectOption(value);
    const actual=await repair.getByRole("status").innerText();
    for(const part of parts)assert(actual.includes(part),actual);
  }
  return {invitations:trials,applications:Object.keys(checks).length};
}

module.exports=capacity;
