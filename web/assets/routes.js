/* A directed, unweighted shortest path. No other graph is queried. */
(() => {
  "use strict";
  const panel = document.querySelector("#trace");
  const form = panel.querySelector("form");
  const fields = form.elements;
  const source = fields.from;
  const target = fields.to;
  const method = fields.mode;
  const records = JSON.parse(document.querySelector("#reference-map").textContent);
  const basis = {
    core: "All title matches in the XML and all citation tags. The XML retains some earlier wording.",
    html: "Keep title excerpts found in the provision on 1 January 2025, including text marked for later use. Keep citation tags.",
    markers: "Require the excerpt at the requested paragraph marker. This loses some passages whose words are present. Keep citation tags.",
    unflagged: "Keep excerpts on the page outside blocks marked Prospective or Valid from a later date. Keep citation tags. These checks cannot establish legal effect.",
    exclude: "Exclude title matches under a Prospective label in the XML. This still includes some later starts. Keep citation tags.",
    tags: "Use only the publisher’s explicit citation tags pointing to another instrument in the sample.",
    expanded: "Include mentions in table cells as well as the XML title matches and citation tags."
  };
  const names = new Map([...source.options].map(o => [o.value,o.label]));
  const linkTo = id => "atlas-" + id.replaceAll("/", "-") + ".html";

  // Mark a vertex seen when queued, so a cycle cannot grow the work list.
  function findPath(start,end,mode) {
    const next = new Map();
    for (const [s,t,methods] of records) {
      if (mode !== "expanded" && !methods.includes(mode)) continue;
      if (!next.has(s)) next.set(s,[]);
      next.get(s).push({id:t,methods});
    }
    const paths = [[{id:start}]];
    const seen = new Set([start]);
    for (const path of paths) {
      const last = path.at(-1);
      if (last.id === end) return path;
      for (const step of next.get(last.id) || []) {
        if (seen.has(step.id)) continue;
        paths.push(path.concat(step));
        seen.add(step.id);
      }
    }
    return null;
  }
  function how(methods,mode) {
    if (!methods.includes("core")) return "Table cell";
    if (mode === "tags") return "Citation tag";
    if (methods.includes("tags")) return "Title and citation tag";
    if (!methods.includes("html")) return "Earlier wording in the XML";
    if (mode==="markers") return "At the paragraph marker";
    if (!methods.includes("exclude")) return "Prospective text only";
    if (!methods.includes("unflagged")) return "Text with a start warning";
    return "Full title";
  }
  function render() {
    const path = findPath(source.value,target.value,method.value);
    const summary = panel.querySelector(".route-result");
    panel.querySelector(".route-basis").textContent = basis[method.value];
    const chain = panel.querySelector(".chain");
    chain.replaceChildren();
    if (!path) {
      summary.textContent = "No route found with this evidence. Try including more sources or reversing the direction.";
    } else if (path.length === 1) {
      summary.textContent = "Both selections are the same instrument. Choose another to trace a reference.";
    } else {
      const n = path.length - 1;
      summary.textContent = n === 1 ? "One direct reference" : "A shortest route has " + n + " steps";
      for (const [i,step] of path.entries()) {
        const node = document.createElement("li");
        const href = document.createElement("a");
        href.href = linkTo(step.id);
        href.textContent = names.get(step.id);
        node.append(href);
        if (i < n) {
          const next = path[i+1];
          const link = document.createElement("a");
          link.className = "edge";
          link.href = linkTo(step.id) + "#to-" + next.id.replaceAll("/", "-");
          link.textContent = how(next.methods,method.value) + " · Read the passage";
          link.setAttribute("aria-label",link.textContent + " leading to " + names.get(next.id));
          node.append(link);
        }
        chain.append(node);
      }
    }
    const params = new URLSearchParams(new FormData(form));
    panel.querySelector("[data-permalink]").href = "atlas.html?" + params.toString() + "#trace";
  }
  const initial = new URLSearchParams(location.search);
  for (const input of [source,target,method]) {
    const value = initial.get(input.name);
    if ([...input.options].some(o => o.value === value)) input.value = value;
  }
  form.addEventListener("change",render);
  form.addEventListener("submit",event=>{event.preventDefault();render();});
  render();
  panel.hidden = false;
})();
