/* These are saved page numbers for the particular editions in this index. */
document.addEventListener("DOMContentLoaded", () => {
  "use strict";
  const box = document.querySelector("#lookup");
  const one = sel => box.querySelector(sel);
  const rows = JSON.parse(document.querySelector("#para-data").textContent);
  const form = one("form");
  const {judgment, para} = form.elements;
  const part = one('[name="part"]');
  const hints = one(".para-hints"), result=one(".para-result");
  const prev=one("[data-prev]"), next=one("[data-next]");
  const status = one("[role=status]");
  const set = (sel, text) => { one(sel).textContent = text; };
  const index = new Map(rows.map(r=>[r.key, LexfoldLookup.normal(r.name+" "+r.citation)]));
  const get = key => rows.find(r=>r.key===key);
  let current, number;

  function clear() {
    current=null;
    hints.replaceChildren();
    hints.hidden=true;
    result.hidden=true;
    status.classList.remove("sr");
    status.textContent="";
  }
  function switchPart(r) {
    one(".para-part").hidden = !r?.appendix;
    if (!r?.appendix) part.value="reasons";
  }
  function locate(r,n) {
    clear();
    switchPart(r);
    const appendix=part.value==="appendix";
    const last=appendix?r.appendix.length:r.last;
    const name=r.name+(appendix?" · Appendix":"");
    judgment.value=r.citation;
    para.value=n;
    if (!n) {
      status.textContent=name+" · Enter a paragraph from 1 to "+last+".";
      para.focus();
      return;
    }
    if (!/^[1-9][0-9]*$/.test(n) || Number(n)>last) {
      status.textContent="Choose one paragraph from 1 to "+last+" for "+name+".";
      return;
    }
    current=r;
    number=Number(n);
    const [physical,printed]=appendix?r.appendix[number-1].slice(1,3):
      r.groups.find(([first,end])=>number>=first && number<=end).slice(2);
    set("[data-cite]",r.citation+(appendix?" Appendix":"")+" ["+number+"]");
    set("[data-title]",r.name);
    set("[data-print]","Printed page "+printed);
    set("[data-link]","Open PDF page "+physical);
    one("[data-pdf]").href=r.pdf+"#page="+physical;
    one("[data-web]").href=r.html;
    one("[data-reading]").href="readings.html#case-"+r.key;
    const target=(n,app)=>"paragraphs.html?case="+r.key+"&para="+n+(app?"&part=appendix":"")+"#lookup";
    one("[data-share]").href=target(number,appendix);
    const difference=!appendix && r.marked[number];
    one(".wording-note").hidden=!difference;
    const sky = !!r.appendix && (appendix || number===476 || number<=r.appendix.length);
    one(".sky-note").hidden=!sky;
    if (sky) {
      const clash=appendix?number===1:number===476;
      set("[data-numbering]",clash?
        "The web text labels both the first appendix paragraph and the start of Lord Reed’s opinion 476.":
        "The appendix and main reasons use separate numbers. This result uses the "+(appendix?"appendix.":"main reasons."));
      const other=clash?(appendix?476:1):number;
      set("[data-switch]",(appendix?"Main paragraph ":"Appendix paragraph ")+other);
      one("[data-switch]").href=target(other,!appendix);
    }
    if (difference) {
      set("[data-difference]",difference[1]);
      one("[data-difference]").href="editions.html#variant-"+difference[0];
      const later=one("[data-later]");
      later.hidden=physical===difference[2];
      later.textContent="See the difference on PDF page "+difference[2];
      later.href=r.pdf+"#page="+difference[2];
    }
    prev.disabled=number<=1;
    next.disabled=number>=last;
    result.hidden=false;
    status.classList.add("sr");
    status.textContent=name+" "+r.citation+", paragraph "+number+", PDF page "+physical+
      ", printed page "+printed+"."+(difference?" The editions differ.":"");
  }
  function parse(input) {
    const s=input.trim();
    const cite=/^(?:\[(\d{4})\]|(\d{4}))\s*UKSC\s*(\d+)(?:\s*(?:,?\s*(?:at\s+)?(?:para(?:graph)?\.?\s*)?)(?:\[(\d+)\]|\s+(\d+)))?$/i.exec(s);
    if(cite) {
      const row=get((cite[1]||cite[2])+"-"+cite[3]);
      return {cases:row?[row]:[],pin:cite[4]||cite[5]};
    }
    const suffix=/(?:\s+|\s*,\s*)(?:at\s+)?(?:\[(\d+)\]|para(?:graph)?\.?\s*(\d+))$/i.exec(s);
    const name=suffix?s.slice(0,suffix.index):s;
    const q=LexfoldLookup.query(name);
    const exact=rows.filter(r=>LexfoldLookup.normal(r.name)===q.phrase);
    const cases=exact.length?exact:rows.filter(r=>LexfoldLookup.accepts(index.get(r.key),q));
    return {cases:q.parts.length?cases:[],pin:suffix?.[1]||suffix?.[2]};
  }
  function search(commit) {
    clear();
    if(!judgment.value.trim()) {
      switchPart(null);
      if(commit)status.textContent="Enter a name or a UKSC citation.";
      return;
    }
    const {cases,pin}=parse(judgment.value);
    switchPart(cases.length===1?cases[0]:null);
    const value=para.value.trim();
    if(pin && value && pin!==value) {
      status.textContent="The two paragraph numbers differ. Keep just one, or make them the same.";
      return;
    }
    const chosen=pin||value;
    if(!cases.length) {
      status.textContent="No matching judgment. Try the year and UKSC number, or browse the list below.";
      return;
    }
    if(cases.length===1 && commit) {
      locate(cases[0],chosen);
      return;
    }
    const limit=8;
    if(cases.length>limit) {
      status.textContent=cases.length+" judgments match. Type more of the name or citation.";
      return;
    }
    status.textContent=cases.length===1?"One match.":cases.length+" judgments match. Choose one.";
    for(const r of cases) {
      const b=document.createElement("button");
      b.type="button";
      b.textContent=r.name+" "+r.citation;
      b.addEventListener("click",()=>{
        locate(r,chosen);
        if(current)one("[data-pdf]").focus();
        else para.focus();
      });
      hints.append(b);
    }
    hints.hidden=false;
  }
  form.addEventListener("submit",e=>{e.preventDefault();search(true);});
  judgment.addEventListener("input",()=>search(false));
  // A second full citation replaces the paragraph from a previous result.
  judgment.addEventListener("paste",e=>{
    if(e.clipboardData && parse(e.clipboardData.getData("text")).pin && current)para.value="";
  });
  para.addEventListener("input",clear);
  part.addEventListener("change",()=>search(true));
  one("[data-clear]").addEventListener("click",()=>{
    clear();
    switchPart(null);
    judgment.value=para.value="";
    judgment.focus();
  });
  for(const b of box.querySelectorAll("[data-example]")) b.addEventListener("click",()=>{
    const [year,id,n]=b.dataset.example.split("-");
    locate(get(year+"-"+id),n);
    one("[data-pdf]").focus();
  });
  prev.addEventListener("click",()=>{if(current)locate(current,String(number-1));});
  next.addEventListener("click",()=>{if(current)locate(current,String(number+1));});
  box.hidden=false;
  const params=new URLSearchParams(location.search);
  if(params.has("case")) {
    const r=get(params.get("case"));
    const requested=params.get("part")||"reasons";
    if(r && requested!=="reasons" && !(r.appendix && requested==="appendix"))
      status.textContent="This part is unavailable. Check the judgment and the part.";
    else if(r) {
      part.value=requested;
      locate(r,params.get("para")||"");
    }
    else status.textContent="This judgment is outside the index. Check the neutral citation.";
  } else if(params.has("q")) {
    judgment.value=params.get("q");
    para.value=params.get("para")||"";
    search(true);
  }
});
