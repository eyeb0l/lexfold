/* Filter the text readers have on the page. Topic and article matches include
   their results. A theorem match can also open a single row in context. */
document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector(".proof-lookup");
  const input = form.elements.q;
  const status = form.querySelector("[role=status]");
  const {normal, query, accepts} = LexfoldLookup;
  const all = (root, selector) => [...root.querySelectorAll(selector)];
  const topics = all(document, ".proof-topic");
  const entries = all(document, ".proof-study").map(element => {
    const set = element.querySelector(".proof-set");
    const file = element.querySelector("[download]").getAttribute("href").split("/").pop();
    const subject = element.closest("section").querySelector("h2").textContent;
    const context = normal([subject, file, element.querySelector(".point").textContent,
      element.querySelector(".reading-limit").textContent].join(" "));
    const rows = all(set, "li").map(item => {
      const declaration = item.querySelector(".formal strong").textContent;
      const words = declaration.replaceAll("_", " ").replace(/([a-z])([A-Z])/g, "$1 $2");
      const index = normal([item.querySelector("p").textContent, declaration, words,
        item.querySelector(".line-id").textContent, item.querySelector("code").textContent].join(" "));
      return {item, index, name: normal(declaration)};
    });
    return {element, context, rows, set, file: normal(file), label: set.querySelector("summary b")};
  });
  const names = new Set(entries.flatMap(entry => entry.rows.map(row => row.name)));
  const files = new Set(entries.map(entry => entry.file));
  let pending;
  function save(clear) {
    clearTimeout(pending);
    const url = new URL(location.href);
    if (input.value.trim()) url.searchParams.set("q", input.value.trim());
    else url.searchParams.delete("q");
    if (clear) url.hash = "";
    try { history.replaceState(null, "", url); } catch { /* Local read-only views */ }
  }
  function apply() {
    const request = query(input.value);
    const active = Boolean(request.phrase);
    const exact = names.has(request.phrase);
    const file = files.has(request.phrase);
    let studies = 0, results = 0;
    for (const entry of entries) {
      const {context, element, rows, set, label} = entry;
      const groupMatch = file ? entry.file === request.phrase : !active || (!exact && accepts(context, request));
      let total = 0;
      for (const {item, index, name} of rows) {
        if (exact) item.hidden = name !== request.phrase;
        else item.hidden = !groupMatch && (file || !accepts(context + " " + index, request));
        if (!item.hidden) total++;
      }
      element.hidden = !total;
      if (total) studies++;
      results += total;
      label.textContent = total === rows.length ? total + " results" : total + " of " + rows.length + " results";
      if (active && entry.initial === undefined) entry.initial = set.open;
      if (active) set.open = total > 0 && !groupMatch;
      else if (entry.initial !== undefined) {
        set.open = entry.initial;
        delete entry.initial;
      }
    }
    for (const topic of topics) topic.hidden = !topic.querySelector("article:not([hidden])");
    status.textContent = !results ? "No results. Try a shorter query or clear the search." :
      results + (results === 1 ? " result" : " results") + " in " +
      studies + (studies === 1 ? " study" : " studies");
    dispatchEvent(new Event("scroll"));
  }
  function reveal() {
    const target = document.getElementById(location.hash.slice(1));
    if (!target?.closest(".proof-topic")) return;
    if (target.closest("[hidden]") || target.matches(".proof-topic") && input.value) {
      input.value = "";
      save(false);
      apply();
    }
    if (target.matches("li")) {
      target.closest(".proof-set").open = true;
      target.querySelector(".formal details").open = true;
    }
    requestAnimationFrame(() => target.scrollIntoView({block: "start"}));
  }
  form.addEventListener("submit", e => { e.preventDefault(); save(true); });
  form.addEventListener("input", () => {
    apply();
    // WebKit limits history edits in long typing sessions. Update what a
    // reader sees immediately, then record the query once typing pauses.
    clearTimeout(pending);
    pending = setTimeout(() => save(true), 400);
  });
  input.addEventListener("change", () => save(true));
  form.addEventListener("reset", e => {
    e.preventDefault();
    input.value = "";
    apply();
    save(true);
    input.focus();
  });
  addEventListener("hashchange", reveal);
  addEventListener("repeatfragment", reveal);
  input.value = new URL(location.href).searchParams.get("q") || "";
  form.hidden = false;
  apply();
  reveal();
});
