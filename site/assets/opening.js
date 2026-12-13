/* Compare both lists against one choice of positive judgments. */
(() => {
  "use strict";
  const box = document.getElementById("compare");
  const data = JSON.parse(document.getElementById("pair-results").textContent);
  const form = box.querySelector("form");
  const {period, rule} = form.elements;
  const options = box.querySelector("[data-choices]");
  const params = new URLSearchParams(location.search);
  for (const field of [period, rule]) {
    const value = params.get(field.name);
    if ([...field.options].some(o => o.value === value)) field.value = value;
  }
  const text = (node, content) => { node.textContent = content; };
  const counters = {"both":"Both searches", "added":"Wider only", "neither":"Neither"};
  let rows = [];
  function select(included = new Set()) {
    rows = data.filter(r => period.value === "all" || r.year === period.value);
    text(box.querySelector("#rule-note"), rule.selectedOptions[0].dataset.help);
    options.replaceChildren();
    for (const row of rows) {
      if (row.rules[rule.value] !== "open") continue;
      const entry = document.createElement("div");
      const label = document.createElement("label");
      const check = document.createElement("input");
      check.type = "checkbox";
      check.checked = included.has(row.key);
      check.value = row.key;
      check.dataset.bucket = row.search;
      const name = row.name + " [" + row.year + "] UKSC " + row.key.split("-")[1];
      check.setAttribute("aria-label","Count " + name + " · " + counters[row.search]);
      label.append(check,counters[row.search]);
      const jump = document.createElement("a");
      jump.href = "readings.html#case-" + row.key;
      text(jump,name);
      entry.append(label,jump);
      options.append(entry);
    }
    draw();
  }

  function draw() {
    const include = [...options.querySelectorAll(":checked")].map(c=>c.value);
    const positive = rows.filter(r => r.rules[rule.value] === "yes" || include.includes(r.key));
    const total = positive.length;
    text(box.querySelector("[data-number]"),include.length+" of "+options.childElementCount+" selected");
    const count = (xs,broad) => xs.filter(r=>broad ? r.search !== "neither" : r.search === "both").length;
    const opened = count(rows,false), wider = count(rows,true);
    const found = count(positive,false), more = count(positive,true);
    const year = period.value === "all" ? "" : "year="+period.value+"&";
    for (const [key, screen, n, size] of [["narrow","both",found,opened], ["wide","wide",more,wider]]) {
      const row = box.querySelector('[data-bar="'+key+'"]');
      row.querySelector("a").href = "readings.html?"+year+"screen="+screen+"#register";
      for (const [measure, denominator] of [["coverage",total],["yield",size]]) {
        const cell = row.querySelector('[data-measure="'+measure+'"]');
        text(cell.querySelector("b"),n+" of "+denominator);
        cell.querySelector(".rate-strip span").style.width = (100*n/denominator)+"%";
      }
    }
    const noun = more-found === 1 ? " positive judgment" : " positive judgments";
    const missed = total-more;
    const relation = (found*wider === more*opened) ? "Both lists have the same proportion of positives."
      : (found*wider > more*opened ? "The narrow list" : "The wider list") + " has a higher proportion of positives.";
    text(box.querySelector(".rate-summary"),"Opening "+(wider-opened)+" more files finds "+(more-found)+" more"+noun+
      ". Both searches miss "+missed+" of the "+total+". "+relation);
    const link = new URLSearchParams({period:period.value,rule:rule.value});
    if (include.length) link.set("include",include.join(","));
    box.querySelector("[data-permalink]").href = "opening.html?"+link+"#compare";
  }
  form.addEventListener("change",e => {
    if (e.target === period || e.target === rule) select();
    else draw();
  });
  form.addEventListener("reset",e => {
    e.preventDefault();
    period.value = "2025";
    rule.value = "paired";
    box.querySelector("details").open = false;
    select();
  });
  for (const button of box.querySelectorAll("[data-fill]")) button.addEventListener("click",()=>{
    for (const check of options.querySelectorAll("input"))
      check.checked = button.dataset.fill === "all" || check.dataset.bucket === button.dataset.fill;
    draw();
  });
  select(new Set((params.get("include")||"").split(",")));
  box.hidden = false;
  if (params.has("include") && options.querySelector(":checked")) box.querySelector("details").open = true;
})();
