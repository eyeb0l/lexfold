/* Native pages and disclosures work without this module. No network service is used. */
(() => {
  "use strict";

  const one = (selector, root = document) => root.querySelector(selector);
  const all = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const create = (tag, text) => {
    const element = document.createElement(tag);
    if (text) element.textContent = text;
    return element;
  };

  const {normal} = LexfoldLookup;

  function updateQuery(values, clearHash = false) {
    const url = new URL(location.href);
    for (const [name, value] of Object.entries(values)) {
      if (value) url.searchParams.set(name, value);
      else url.searchParams.delete(name);
    }
    if (clearHash) url.hash = "";
    // Some file viewers disallow replaceState. Filters still work locally.
    try { history.replaceState(null, "", url); } catch {}
  }

  const menu = one(".menu-toggle");
  const nav = one("#main-nav");
  const narrow = matchMedia("(max-width: 62rem)");
  function showMenu(open) {
    menu.hidden = !narrow.matches;
    menu.setAttribute("aria-expanded", String(open));
    nav.hidden = narrow.matches && !open;
  }
  showMenu(false);
  narrow.addEventListener("change", () => showMenu(false));
  menu.addEventListener("click", () => {
    const opening = nav.hidden;
    showMenu(opening);
    if (opening) one("a",nav).focus();
  });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && narrow.matches && !nav.hidden && !one("dialog[open]")) {
      showMenu(false);
      menu.focus();
    }
  });

  // During deferred script execution the fragment is already on the URL
  // but the browser may not yet have assigned the CSS :target pseudo-class.
  function fragmentTarget() {
    if (!location.hash) return null;
    try { return document.getElementById(decodeURIComponent(location.hash.slice(1))); }
    catch { return null; }
  }
  const panels = all("[data-filter]");
  for (const panel of panels) {
    const list = document.getElementById(panel.dataset.filter);
    const entries = all("[data-item]", list).map(el => ({
      el, index: normal(el.dataset.search || el.textContent)
    }));
    const fields = all("select, input", panel);
    const query = one('input[type="search"]', panel);
    const options = all("select", panel);
    const status = one("[role=status]", panel);
    const prefix = panels.length === 1 ? "" : panel.dataset.filter + "-";
    const pageKey = prefix + "page";
    const size = Number(list.dataset.pageSize) || Math.max(1, entries.length);
    const params = new URLSearchParams(location.search);
    let page = Number(params.get(pageKey)) || 1;
    let showingAll = params.get(pageKey) === "all";
    let matches = [];
    for (const field of fields) {
      const value = params.get(prefix + field.name);
      if (value && (field.tagName !== "SELECT" || [...field.options].some(o => o.value === value))) {
        field.value = value;
      }
    }
    function pager(position) {
      const bar = create("div");
      bar.className = "page-links";
      const prev = create("button","Previous");
      const next = create("button","Next");
      const expand = create("button");
      const indicator = create("span");
      bar.append(prev, indicator, next, expand);
      for (const button of [prev, next, expand]) {
        button.type = "button";
        button.setAttribute("aria-controls",list.id);
      }
      bar.setAttribute("role","group");
      bar.setAttribute("aria-label",panel.getAttribute("aria-label") + " results, " + position);
      function move(nextPage, allItems = false) {
        page = nextPage;
        showingAll = allItems;
        paint(true);
        const first = matches[showingAll ? 0 : (page - 1) * size]?.el;
        if (!first) return;
        const target = one("summary,a,button",first) || first;
        if (target === first) target.tabIndex = -1;
        target.focus({preventScroll:true});
        top.bar.scrollIntoView({block:"start"});
      }
      prev.addEventListener("click", () => move(page - 1));
      next.addEventListener("click", () => move(page + 1));
      expand.addEventListener("click", () => move(1, !showingAll));
      return {bar,render(pageCount) {
        bar.hidden = pageCount <= 1;
        prev.hidden = next.hidden = indicator.hidden = showingAll;
        prev.disabled = page <= 1;
        next.disabled = page >= pageCount;
        indicator.textContent = "Page " + page + " of " + pageCount;
        expand.textContent = showingAll ? "Show in pages" : "Show all " + matches.length.toLocaleString("en-GB");
      }};
    }
    const top = pager("top");
    const bottom = pager("bottom");
    list.before(top.bar);
    list.after(bottom.bar);
    const targeted = () => {
      const here = fragmentTarget();
      return here && list.contains(here) ? here.closest("[data-item]") : null;
    };
    function paint(save = false) {
      const count = matches.length;
      const pageCount = Math.ceil(count / size);
      if (!Number.isInteger(page) || page < 1 || page > pageCount || showingAll) page = 1;
      const start = (page - 1) * size;
      const stop = showingAll ? count : Math.min(start + size,count);
      const included = new Set(matches);
      const visible = new Set(matches.slice(start,stop));
      for (const item of entries) {
        item.el.hidden = !visible.has(item);
        item.el.toggleAttribute("data-other-page", included.has(item) && item.el.hidden);
      }
      top.render(pageCount);
      bottom.render(pageCount);
      const total = entries.length.toLocaleString("en-GB");
      status.textContent = count === 0
        ? "No matches. Try fewer words or clear the filters."
        : (count > size && !showingAll ? "Showing " + (start+1) + "–" + stop + " of " : "")
          + count.toLocaleString("en-GB") + (count === entries.length ? " total" : " matching out of " + total);
      panel.classList.toggle("is-empty", !count);
      if (save) {
        const values = Object.fromEntries(fields.map(f => [prefix + f.name, f.value]));
        values[pageKey] = showingAll && pageCount > 1 ? "all" : page > 1 ? page : "";
        updateQuery(values, Boolean(targeted()?.hidden));
      }
      panel.dispatchEvent(new CustomEvent("filtered", {detail:{count}}));
    }
    function filter() {
      const request = LexfoldLookup.query(query.value);
      matches = entries.filter(({el, index}) => LexfoldLookup.accepts(index,request) &&
        options.every(input => !input.value || (el.dataset[input.name] || "").split("|").includes(input.value)));
    }
    function edit() {
      page = 1;
      filter();
      paint(true);
    }
    function reveal(initial) {
      const target = targeted();
      if (!target) {
        if (initial) paint();
        return;
      }
      let index = matches.findIndex(item => item.el === target);
      if (index < 0) {
        for (const f of fields) f.value = "";
        filter();
        index = matches.findIndex(item => item.el === target);
      }
      const wasHidden = target.hidden;
      page = Math.floor(index / size) + 1;
      paint(!initial || wasHidden);
      // A record can contain several destinations. Let the disclosures open
      // before moving to the linked passage, even on a second visit.
      const passage = fragmentTarget();
      requestAnimationFrame(() => {
        if (target.hidden || passage !== fragmentTarget()) return;
        if (!initial) {
          const focus = passage.matches("a[href],button,summary,[tabindex]") ? passage :
            one("summary,a[href],button",passage) || one("summary,a[href],button",target);
          if (focus) focus.focus({preventScroll:true});
        }
        passage.scrollIntoView({block:"start"});
      });
    }
    panel.addEventListener("input", edit);
    panel.addEventListener("change", e => {if (e.target.tagName === "SELECT") edit();});
    panel.addEventListener("submit", e => { e.preventDefault(); edit(); });
    panel.addEventListener("reset", () => requestAnimationFrame(() => {
      showingAll = false;
      edit();
      query.focus();
    }));
    panel.hidden = false;
    for (const link of all("[data-filter-link]")) {
      if (link.dataset.filterLink === list.id) link.hidden = false;
    }
    filter();
    reveal(true);
    addEventListener("hashchange", () => reveal(false));
    addEventListener("repeatfragment", () => reveal(false));
  }

  // A link directly to a finding opens all enclosing disclosures, including
  // on first load from the local search index.
  function revealTarget() {
    const target = fragmentTarget();
    if (!target || target === document.body) return;
    let opened = false;
    for (let item = target.closest("details"); item; item = item.parentElement.closest("details")) {
      if (!item.open) { item.open = true; opened = true; }
    }
    if (opened) requestAnimationFrame(() => target.scrollIntoView({block: "start"}));
  }
  addEventListener("hashchange", revealTarget);
  addEventListener("repeatfragment", revealTarget);
  document.addEventListener("click", event => {
    const link = event.target.closest("a");
    if (link?.hash && link.href === location.href && !event.defaultPrevented &&
        !event.altKey && !event.ctrlKey && !event.shiftKey && !event.metaKey)
      dispatchEvent(new Event("repeatfragment"));
  });
  revealTarget();

  // Keep the long contents lists out of the way on phones. On larger screens
  // the reader can see which section is at the top of the viewport.
  const contents = all(".contents").find(section => one("ol",section));
  if (contents) {
    const heading = one("h2", contents);
    const list = one("ol", contents);
    const toggle = create("button");
    toggle.type = "button";
    toggle.append(...heading.childNodes);
    heading.append(toggle);
    list.id = "section-links";
    toggle.setAttribute("aria-controls",list.id);
    const expand = value => {
      list.hidden = narrow.matches && !value;
      toggle.setAttribute("aria-expanded",String(!list.hidden));
      toggle.disabled = !narrow.matches;
    };
    expand(false);
    narrow.addEventListener("change", () => expand(false));
    toggle.addEventListener("click", () => expand(list.hidden));
    const items = all('a[href^="#"]',list).map(link => ({
      link, target: document.getElementById(link.hash.slice(1))
    })).filter(s => s.target);
    let queued = false;
    function readingPosition() {
      queued = false;
      const position = Math.min(innerHeight / 4, 160);
      const visible = items.filter(item => !item.target.closest('[hidden]') && item.target.getBoundingClientRect().top <= position);
      const active = visible.at(-1);
      for (const item of items) {
        if (item === active) item.link.setAttribute("aria-current","location");
        else item.link.removeAttribute("aria-current");
      }
    }
    addEventListener("scroll", () => {
      if (!queued) { queued = true; requestAnimationFrame(readingPosition); }
    },{passive:true});
    readingPosition();
  }

  let toClose = [];
  let printed = [];
  addEventListener("beforeprint", () => {
    printed = all("[data-other-page][hidden]");
    printed.forEach(row => { row.hidden = false; });
    toClose = all("details:not([open])").filter(d => !d.closest("[data-item][hidden]"));
    toClose.forEach(d => { d.open = true; });
  });
  addEventListener("afterprint", () => {
    toClose.forEach(d => { d.open = false; });
    printed.forEach(row => { row.hidden = true; });
    toClose = [];
    printed = [];
  });

  // A small, lazily loaded search index. Build results as DOM text, even for a
  // query supplied by a link or a title supplied by an external publisher.
  const search = one("[data-search-form]");
  if (!search) return;
  const dialog = one("#quick-search");
  const query = search.elements.q;
  const kind = search.elements.kind;
  const results = one(".results",search);
  const status = one(".search-status",search);
  const more = one(".more-results",search);
  const directory = one("#directory");
  let documents;
  let pending;
  let limit = dialog ? 5 : 20;
  let latest = 0;

  function loadIndex() {
    if (documents) return Promise.resolve(documents);
    if (!pending) pending = new Promise((resolve,reject) => {
      const script = create("script");
      script.src = "assets/search-index.js";
      script.onload = () => {
        if (!Array.isArray(window.lexfoldIndex)) { reject(); return; }
        documents = LexfoldLookup.prepare(window.lexfoldIndex);
        resolve(documents);
      };
      script.onerror = () => { pending = null; reject(); };
      document.head.append(script);
    });
    return pending;
  }

  function excerpt(text, terms) {
    if (!text) return "";
    const location = terms.map(term => text.toLowerCase().indexOf(term)).find(index => index >= 0);
    const start = Math.max(0, (location || 0) - 55);
    const cut = start > 0 ? Math.max(0, text.lastIndexOf(" ",start) + 1) : 0;
    let snippet = text.slice(cut,cut+185);
    if (cut+185<text.length) snippet = snippet.replace(/\s+\S*$/,"") + "…";
    return (cut ? "…" : "") + snippet;
  }
  function paint(node, text, terms) {
    const parts = terms.filter(w => w.length >= 2);
    if (!parts.length) { node.textContent = text; return; }
    const pattern = new RegExp("(" + parts.map(w => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")", "gi");
    text.split(pattern).forEach((part,i) => node.append(i % 2 ? create("mark",part) : part));
  }

  function suggestion(href, text) {
    const link = create("a");
    link.href = href;
    link.append(create("strong",text));
    return link;
  }

  async function showResults(save = false, append = false) {
    const run = ++latest;
    const raw = query.value.trim();
    const request = LexfoldLookup.query(raw);
    const {phrase,parts:terms} = request;
    const filter = kind?.value || "";
    if (!append) limit = dialog ? 5 : 20;
    if (save && !dialog) updateQuery({q:raw,kind:filter});
    if (!append) results.replaceChildren();
    if (directory) directory.hidden = Boolean(phrase || filter);
    if (!phrase && !filter) {
      if (!dialog) { status.textContent = ""; more.hidden = true; return; }
      status.textContent = "Suggested reading";
      results.append(
        suggestion("authority.html","What survives a later ruling?"),
        suggestion("rules.html#tax","Test the tax thresholds"),
        suggestion("atlas.html","Find a piece of legislation")
      );
      return;
    }
    if (raw.length > 250) {
      status.textContent = "Please shorten your search to 250 characters.";
      if (!dialog) more.hidden = true;
      return;
    }
    if (!documents) status.textContent = "Opening the local index…";
    try { await loadIndex(); }
    catch {
      status.textContent = "The search index is unavailable. Browse by collection instead.";
      if (directory) directory.hidden = false;
      else results.replaceChildren(suggestion("report.html","Browse the research"));
      if (!dialog) more.hidden = true;
      return;
    }
    if (run !== latest) return;
    const matches = LexfoldLookup.find(documents,request,filter);
    if (append) limit += 20;
    const total = matches.length;
    const shown = Math.min(limit,total);
    status.textContent = total ? (shown < total ? `Showing ${shown} of ${total} results` : `${total} result${total===1?"":"s"}`)
      : "No matches. Try a shorter phrase, another spelling or a broader collection.";
    const firstNew = append ? results.childElementCount : 0;
    for (const {doc} of matches.slice(firstNew,limit)) {
      const link = create("a");
      link.href = doc.href;
      const title = create("strong");
      paint(title,doc.title,terms);
      link.append(create("small",doc.type + (doc.label && doc.label !== doc.title ? " · " + doc.label : "")),title);
      if (!dialog && doc.text) {
        const subtitle = create("p");
        paint(subtitle,excerpt(doc.text,terms),terms);
        link.append(subtitle);
      }
      results.append(link);
    }
    if (append) results.children[firstNew]?.focus();
    if (!dialog) more.hidden = shown === total;
  }
  query.addEventListener("input", () => showResults(true));
  kind?.addEventListener("change", () => showResults(true));
  search.addEventListener("keydown", e => {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    if (e.target !== query && e.target.tagName !== "A") return;
    const items = [query,...all("a",results)];
    e.preventDefault();
    items[(items.indexOf(e.target)+(e.key==="ArrowUp"?-1:1)+items.length)%items.length].focus();
  });
  if (dialog && typeof dialog.showModal === "function") {
    const open = () => {
      if (!nav.hidden && narrow.matches) showMenu(false);
      dialog.showModal();
      query.focus();
      query.select();
      showResults();
    };
    one(".search-link").addEventListener("click", e => {
      if (e.metaKey || e.ctrlKey || e.altKey || e.shiftKey) return;
      e.preventDefault();
      open();
    });
    document.addEventListener("keydown",e => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k" && !dialog.open) {
        e.preventDefault(); open();
      }
    });
    one("[data-close]",dialog).addEventListener("click",() => dialog.close());
    dialog.addEventListener("click", e => {
      if (e.target !== dialog) return;
      const b = dialog.getBoundingClientRect();
      if (e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom) dialog.close();
    });
    results.addEventListener("click", e => { if (e.target.closest("a")) dialog.close(); });
  } else if (!dialog) {
    search.hidden = false;
    const params = new URLSearchParams(location.search);
    query.value = params.get("q") || "";
    kind.value = params.get("kind") || "";
    search.addEventListener("submit", e => { e.preventDefault(); showResults(true); });
    more.addEventListener("click", () => showResults(false,true));
    search.addEventListener("reset", () => requestAnimationFrame(() => { showResults(true); query.focus(); }));
    showResults();
  }
})();
