/* Navigation is optional. Every reference inside the text is an ordinary link. */
addEventListener("DOMContentLoaded", () => {
  "use strict";
  const byId = id => document.getElementById(id);
  const text = byId("statute");
  const guide = document.querySelector(".reading-guide");
  const outline = byId("outline");
  const links = byId("references");
  const journey = byId("journey");
  const outlineField = outline.querySelector("input");
  const narrow = matchMedia("(max-width: 62rem)");
  const ordinaryClick = e => !e.defaultPrevented && e.button === 0 &&
    !e.altKey && !e.ctrlKey && !e.shiftKey && !e.metaKey;
  const local = href => byId(href.slice(1));
  const numbers = n => n.toLocaleString("en-GB");
  const {normal, accepts, query} = LexfoldLookup;
  const toc = Array.from(outline.querySelectorAll("a"), a => {
    const label = normal(a.textContent + " " + a.hash.slice(1));
    return {a, label, dest:local(a.hash)};
  });
  let active = null;
  let pending = false;
  function updateCurrent() {
    pending = false;
    if (!outline.open || outlineField.value || !toc.length) return;
    // The headings are in document order, including in very long Finance Acts.
    let lo=0, hi=toc.length;
    while (lo < hi) {
      const mid = (lo+hi) >>> 1;
      if (toc[mid].dest.getBoundingClientRect().top <= 140) lo=mid+1;
      else hi=mid;
    }
    const found = toc[Math.max(0,lo-1)].a;
    if (active === found) return;
    active?.removeAttribute("aria-current");
    active = found;
    active.setAttribute("aria-current","location");
    const panel = outline.querySelector(".desk-panel");
    if (narrow.matches || panel.matches(":hover") || panel.contains(document.activeElement)) return;
    const bounds = panel.getBoundingClientRect();
    const rect = active.getBoundingClientRect();
    if (rect.bottom > bounds.bottom - 12 || rect.top < bounds.top) {
      panel.scrollTop += rect.top - bounds.top - 72;
    }
  }
  function scheduleUpdate() {
    if (!pending) {
      pending = true;
      requestAnimationFrame(updateCurrent);
    }
  }
  outlineField.closest("label").hidden = false;
  outlineField.addEventListener("input", () => {
    const request = query(outlineField.value);
    let count = 0;
    for (const row of toc) {
      row.a.hidden = !accepts(row.label,request);
      if (!row.a.hidden) count++;
    }
    outline.querySelector(".desk-message").textContent = !outlineField.value ? "" :
      (count ? numbers(count) + " matching" : "No heading found. Try fewer words.");
    scheduleUpdate();
  });
  let reference = null;
  const source = 'a[id^="ref-"], a[id^="out-"]';
  const anchors = Array.from(text.querySelectorAll(source));
  const outward = a => a.id.startsWith("out-");
  const warned = a => a.dataset.reading === "outward";
  const name = a => (outward(a) ? "Outward " : "Link ") + a.id.slice(4) + " · " + a.dataset.from;
  function forget() {
    reference?.classList.remove("chosen");
    reference = null;
    if (journey) journey.hidden = true;
  }
  function show(a, atOrigin) {
    if (!a?.matches(source)) return forget();
    if (a !== reference) forget();
    reference = a;
    a.classList.add("chosen");
    journey.querySelector("[role=status]").textContent = name(a);
    let explanation = outward(a) ? "The published link goes online to legislation.gov.uk." :
      "The published address occurs once.";
    if (a.dataset.address === "repeated") {
      explanation = Number(a.dataset.positions)>1 ?
        "The same address marks several places. This is the first." :
        "The same address appears twice on one number.";
    } else if (a.dataset.address === "restored") {
      explanation = "Restored from the XML. The published page lacks this address.";
    }
    const findings = {
      outward:a.title,
      context:"The printed range appears to refer to a different amendment.",
      local:"The words appear to refer to a provision in this quotation. The link leaves it.",
      other:"The link appears to select a different passage in the named provision.",
      receiving:"Read the underlying law. Its earlier wording is relevant here.",
      wrapper:"The link takes you to the whole insertion. See the note for the precise reference.",
      recorded:"A comparison with the printed words supports this link.",
      disputed:"Disputed. This link leaves the quotation. Both readings stay inside it.",
      across:"Both readings support the link to another quotation.",
      stays:"The link and both readings stay inside this quotation.",
      flagged:"One of our checks flagged this reference. Read the evidence before relying on it."
    };
    const note = findings[a.dataset.reading];
    journey.querySelector("p").textContent = note ? note+(a.dataset.address ? " "+explanation : "") : explanation;
    const back = journey.querySelector(".journey-back");
    back.href = outward(a) ? a.href : atOrigin ? a.hash : "#"+a.id;
    back.textContent = outward(a) ? "Published link ↗" : atOrigin ? "Follow published link" : "Back to the reference";
    const alternative = journey.querySelector(".journey-alt");
    alternative.hidden = !warned(a);
    if (warned(a)) alternative.href=byId("note-"+a.id).querySelector(".alternative").href;
    else alternative.removeAttribute("href");
    const evidence = journey.querySelector(".journey-study");
    evidence.hidden = !a.dataset.study;
    if (a.dataset.study) evidence.href = a.dataset.study;
    else evidence.removeAttribute("href");
    journey.hidden = false;
  }
  function fragment() {
    const target = local(location.hash);
    if (target && text.contains(target) && target.matches(source)) {
      show(target,true);
    } else if (reference && !outward(reference) && reference.hash === location.hash) {
      show(reference,false);
    } else forget();
    scheduleUpdate();
  }
  function focusOn(node) {
    if (!node) return;
    if (!node.matches("a[href], button, input, [tabindex]")) node.tabIndex=-1;
    node.focus({preventScroll:true});
    node.scrollIntoView({block:"center",inline:"nearest"});
  }
  function excerpt(a) {
    const parent = a.closest(".LegRHS,p,li,td,th,h2,h3,h4,h5,h6") || a.parentElement;
    const range = document.createRange();
    range.selectNodeContents(parent);
    range.setEndBefore(a);
    const before = range.toString().trimStart().replace(/\s+/g," ");
    const label = a.textContent.trim();
    range.selectNodeContents(parent);
    range.setStartAfter(a);
    const after = range.toString().trimEnd().replace(/\s+/g," ");
    const left = before.length>49 ? "…"+before.slice(-49) : before;
    const right = after.length>54 ? after.slice(0,54)+"…" : after;
    const address = outward(a) ? a.href : a.hash.slice(1);
    const index = normal([a.dataset.from, a.dataset.origin||"", address, before, label, after].join(" "));
    return {left,label,right,index,a};
  }
  if (links) {
    links.hidden = false;
    const field=links.querySelector("input");
    const select=links.querySelector("select");
    const listing=links.querySelector(".link-listing");
    const more=links.querySelector(".desk-more");
    let entries, matches;
    function append(start) {
      for (const {a,left,label,right} of matches.slice(start,start+30)) {
        const result=document.createElement("a");
        result.href="#"+a.id;
        const place=document.createElement("b");
        place.textContent=name(a);
        const marked=document.createElement("mark");
        marked.textContent=label;
        result.append(place,left,marked,right);
        if (outward(a)) {
          const address=document.createElement("small");
          address.textContent=(a.pathname+a.hash).replaceAll("%20"," ");
          result.append(address);
        }
        listing.append(result);
      }
      more.hidden = listing.childElementCount >= matches.length;
    }
    function filter() {
      entries ??= anchors.map(excerpt);
      const kind = select.value;
      const term = field.value.trim();
      const external = kind==="external" || kind==="outward";
      const exact = external ? /^(?:#?(?:out(?:ward)?|link)[- ]?|#)\s*([0-9,]+)$/i.exec(term) :
        /^(?:#?(?:link|ref)[- ]?|#)\s*([0-9,]+)$/i.exec(term);
      const request = query(term);
      const id = exact && (external ? "out-" : "ref-")+exact[1].replaceAll(",","");
      const address = external && /^(?:https:\/\/|\/)/i.test(term) && term.replaceAll(" ","%20");
      matches = entries.filter(({a,index}) =>
        (outward(a) ? kind==="external" || (kind==="outward" && warned(a)) :
          kind==="all" || kind===a.dataset.address || (kind==="studied" && a.dataset.study) ||
          (kind==="quoted" && a.hasAttribute("data-quote"))) &&
        (id ? id===a.id : address ? address===a.href || address===a.pathname+a.hash : accepts(index,request)));
      links.querySelector(".desk-message").textContent = matches.length ?
        numbers(matches.length) + (matches.length===1 ? " reference" : " references") +
        (kind==="outward" ? ". Only flagged outward links are listed." :
          external ? ". Try ‘out-1’ for a number." : ". Try ‘link 1’ for a number.") :
        "No reference found. Try fewer words or change the filter.";
      listing.replaceChildren();
      append(0);
    }
    more.addEventListener("click", () => {
      const offset=listing.childElementCount;
      append(offset);
      listing.children[offset]?.focus();
    });
    field.addEventListener("input",filter);
    select.addEventListener("change",filter);
    links.addEventListener("toggle", () => {
      if (links.open && !entries) filter();
    });
    text.addEventListener("click", e => {
      const mark = e.target.closest(source);
      if (!mark || !ordinaryClick(e)) return;
      if (outward(mark)) {
        if (!warned(mark)) return;
        e.preventDefault();
        if (narrow.matches) closePanels();
        if (location.hash !== "#"+mark.id) location.hash = mark.id;
        show(mark,true);
        journey.querySelector(".journey-back").focus({preventScroll:true});
      } else show(mark,false);
    });
    journey.querySelector("button").addEventListener("click", () => {
      const current = reference && (!outward(reference) && location.hash === reference.hash ? local(reference.hash) : reference);
      forget();
      focusOn(current);
    });
  }
  const panels = [outline,links].filter(Boolean);
  function closePanels() {
    for (const item of panels) item.open=false;
  }
  for (const item of panels) {
    item.addEventListener("toggle", () => {
      if (item.open) {
        for (const other of panels) if (other !== item) other.open=false;
        scheduleUpdate();
      }
    });
  }
  guide.addEventListener("click", e => {
    const anchor=e.target.closest('a[href^="#"]');
    if (!anchor || !ordinaryClick(e)) return;
    const dest=local(anchor.hash);
    if (narrow.matches) closePanels();
    if (dest?.matches(source) && text.contains(dest)) show(dest,true);
    else if (reference?.hash !== anchor.hash) forget();
    requestAnimationFrame(() => {
      if (location.hash === anchor.hash && dest) focusOn(dest);
    });
  });
  guide.addEventListener("keydown", e => {
    if (e.key !== "Escape") return;
    const panel = panels.find(item=>item.open);
    if (panel) {
      closePanels();
      panel.querySelector("summary").focus();
    }
  });
  function adapt() {
    closePanels();
    outline.open = !narrow.matches;
    scheduleUpdate();
  }
  narrow.addEventListener("change",adapt);
  addEventListener("hashchange",fragment);
  addEventListener("repeatfragment",fragment);
  addEventListener("scroll",scheduleUpdate,{passive:true});
  addEventListener("resize",scheduleUpdate);
  guide.classList.add("enhanced");
  adapt();
  fragment();
  document.fonts.ready.then(() => {
    const target = local(location.hash);
    if (target && text.contains(target)) target.scrollIntoView({block:"start",inline:"nearest"});
    scheduleUpdate();
  });
});
