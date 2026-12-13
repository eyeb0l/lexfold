/* Shared by the local directory filters, quick search and full results.
   Index rows contain only published material. There is no search service. */
const LexfoldLookup = (() => {
  "use strict";
  const abbreviations = {s:"section",reg:"regulation",para:"paragraph",sch:"schedule",art:"article"};
  const normal = value => value.normalize("NFKD").toLowerCase()
    .replace(/[\u0300-\u036f’']/g,"")
    .replace(/(\d),(?=\d)/g,"$1")
    .replace(/(\p{L})(?=\d)/gu,"$1 ")
    .replace(/[\s\-–—/()[\].,;:·?!"“”£]+/g," ").trim()
    .replace(/\b(s|reg|para|sch|art)(?= \d)/g,term=>abbreviations[term]);
  const words = value => [...new Set(normal(value).split(" ").filter(Boolean))];
  const complete = (text,term) => {
    let offset = -1;
    while((offset=text.indexOf(term,offset+1))!==-1) {
      const end=offset+term.length;
      if((!offset || text[offset-1]===" ") && (end===text.length || text[end]===" ")) return true;
    }
    return false;
  };
  // "Mental" is not a match for "environmental". Short abbreviations
  // such as EIR must be whole words. Longer words support typeahead.
  const has = (text,word) => word.length<=3 || /\d/.test(word) ? complete(text,word) :
    text.startsWith(word) || text.includes(" "+word);

  // Do not conflate [2025] UKSC 1 with 10, or the number 15.1 with two
  // unrelated numbers elsewhere on the same page.
  function query(value) {
    let phrase=normal(value);
    const reverse=/^uksc (\d{4}) (\d+)$/.exec(phrase);
    if(reverse)phrase=reverse[1]+" uksc "+reverse[2];
    const citation=/^\d{4} uksc \d+$/.test(phrase);
    const fixed=citation || /^uksc \d+$/.test(phrase) || /\d\.\d/.test(value)
       || /^(?:app[a-z ]+|(?:ukpga|asp|nia|asc|ukla|ukcm|uksi|wsi|ssi|nisr) \d{4}) \d+$/.test(phrase)
       || /^(?:[A-Z]{2,5}-){1,3}(?:D)?\d{1,2}$/i.test(value.trim());
    const parts=words(phrase);
    return {phrase,parts,fixed,citation};
  }

  function accepts(index,request) {
    if(request.fixed) return complete(index,request.phrase);
    return request.parts.every(word=>has(index,word));
  }

  function prepare(rows) {
    return rows.map(([type,href,title,label,text,subjects=[],targets=[]])=>{
      const heading=normal(title);
      const tag=normal(label);
      const body=normal(text);
      const topics=subjects.map(normal);
      let id="";
      if(type==="Judgments")id=heading.match(/\d{4} uksc \d+$/)?.[0]||"";
      else if(type==="Drafts" || type==="Proposals")id=normal(href.split(".")[0]);
      else if(type==="Legislation")id=tag;
      else if(type==="Acts of 2025" || type==="Primary legislation")id=body.match(/\b[a-z]+ 2025 \d+\b/)?.[0]||"";
      const direct=targets.length ? new Map(targets.map(([name,anchor])=>[normal(name),{name,anchor}])) : null;
      return {type,href,title,label,text,heading,tag,body,topics,id,direct};
    });
  }

  function score(doc,{parts,phrase,fixed,citation}) {
    if(!phrase)return 0;
    // Give the record being cited priority over studies citing it, including
    // statute comparisons whose descriptive label is the same case number.
    if(doc.id===phrase)return 3000;
    const inTitle=complete(doc.heading,phrase);
    const inTag=complete(doc.tag,phrase);
    const topic=doc.topics.some(item=>complete(item,phrase));
    const inText=complete(doc.body,phrase);
    if(fixed && !(inTitle || inTag || topic || inText))return -1;
    if(doc.heading===phrase)return 2000;
    if(doc.topics.includes(phrase))return 1100;
    if(doc.tag===phrase)return 950;
    let points=(inTitle?200:0)+(topic?150:0)+(inTag?95:0)+(inText?65:0);
    for(const part of parts) {
      if(complete(doc.heading,part)) points+=20;
      else if(doc.topics.some(t=>complete(t,part))) points+=15;
      else if(complete(doc.tag,part)) points+=10;
      else if(complete(doc.body,part)) points+=4;
      else if(has(doc.heading,part)) points+=9;
      else if(has(doc.tag,part) || doc.topics.some(t=>has(t,part))) points+=6;
      else if(has(doc.body,part)) points+=1;
      else return -1;
    }
    if(inText && doc.type==="Research")points+=35;
    if(inText && doc.type==="Immigration Rules" && /^app/.test(phrase))points+=95;
    if(inTitle && doc.type==="Judgments")points+=citation?250:35;
    return points;
  }

  function find(documents,request,filter="") {
    const matches=[];
    for(const doc of documents) {
      if(filter && doc.type!==filter)continue;
      const target=doc.direct?.get(request.phrase);
      if(target) {
        matches.push({doc:{...doc,title:target.name,href:doc.href.split("#")[0]+"#"+target.anchor},rank:3000});
        continue;
      }
      const rank=score(doc,request);
      if(rank>=0)matches.push({doc,rank});
    }
    matches.sort((a,b)=>b.rank-a.rank);
    if(filter || !request.phrase || request.citation || matches.length<2)return matches;
    // Show different destinations in the small quick-search panel before
    // filling it with examples, pinpoints or editions from the same page.
    const first=[],remaining=[],pages=new Set();
    for(const match of matches) {
      const file=match.doc.href.split(/[?#]/,1)[0];
      if(first.length===5 || pages.has(file) || match.rank < Math.min(50, matches[0].rank/3)) {
        remaining.push(match);
      } else {
        first.push(match);
        pages.add(file);
      }
    }
    return first.concat(remaining);
  }
  return {normal,query,prepare,accepts,find};
})();
if(typeof module!=="undefined" && module.exports) module.exports=LexfoldLookup;
