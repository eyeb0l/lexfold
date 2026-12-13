(() => {
  "use strict";
  const root = document.getElementById("possible-returns");
  if (!root) return;
  const get = sel => root.querySelector(sel);
  const tables = JSON.parse(get('script[type="application/json"]').textContent);
  const select = get('[name="office"]');
  const names = Array.from(select.options, option => option.text);
  const archives = names.indexOf("National Archives");
  const pending = get('[name="extension"]');
  const examples = Array.from(root.querySelectorAll("[data-example]"));
  const flip = get("[data-flip]");
  const integer = value => value.toLocaleString("en-GB");
  const sum = values => values.reduce((x,y) => x + y, 0);
  const grants = (t,broad) => t[0] + t[6] + (broad ? t[1] + t[7] : 0);
  const signed = value => (value < 0 ? "−" : value > 0 ? "+" : "") + Math.abs(value).toFixed(2);
  const presets = [[], [archives], names.map((_,i) => i)];
  // One switch per body. Each option uses two complete matrices, so full
  // grants always form part of the wider outcome in the same return.
  let switched = new Set();

  function choose(ex) {
    switched = new Set(presets[ex]);
    select.value = String(archives);
  }

  function sheet(el, name, cells) {
    el.querySelector("caption span").textContent = name;
    for (const [j, row] of Array.from(el.tBodies[0].rows).entries()) {
      const values = [cells[j], cells[j+6], cells[j+12]];
      values.push(sum(values));
      values.forEach((v,i) => row.cells[i+1].textContent = integer(v));
    }
    const t = el.tFoot.rows[0];
    [0,6,12].forEach((j,i) => t.cells[i+1].textContent = integer(sum(cells.slice(j,j+6))));
    t.cells[4].textContent = integer(sum(cells));
  }

  function outcome(rows, mode, total) {
    const el = get('[data-series="' + mode + '"]');
    const pairs = rows.map(pair => pair.map(row => grants(row,mode === "broad")));
    const counts = [0,1].map(i => sum(pairs.map(p => p[i])));
    const rates = counts.map((n,i) => n / total[i]);
    const delta = signed((counts[1]*total[0] - counts[0]*total[1]) * 100 / (total[0]*total[1]));
    const falls = new Set();
    let five = 0;
    pairs.forEach(([a,b],j) => {
      const [n,m] = rows[j].map(sum);
      const difference = a*m - b*n;
      if (difference > 0) falls.add(j);
      if (20*difference >= n*m) five++;
    });
    el.querySelectorAll(".return-line").forEach((line,j) => {
      line.querySelector("b").textContent = (100*rates[j]).toFixed(2) + "%";
      line.querySelector("i").style.width = (250*rates[j]) + "%";
      line.querySelector("small span").textContent = integer(counts[j]);
    });
    el.querySelector("[data-change]").textContent = delta;
    el.querySelector("[data-fell]").textContent = falls.size;
    el.querySelector("[data-five]").textContent = five;
    return {delta,falls};
  }

  function paint(announce = true) {
    const low = pending.checked ? "closed_lo" : "lo";
    const office = Number(select.value);
    const rows = names.map((name,i) => {
      const [old,newer] = tables[name];
      return switched.has(i) ? [old[low],newer.hi] : [old.hi,newer[low]];
    });
    const total = [0,1].map(i => sum(rows.map(pair => sum(pair[i]))));
    for (const [i,button] of examples.entries()) {
      button.setAttribute("aria-pressed", String(
        presets[i].length === switched.size && presets[i].every(j => switched.has(j))
      ));
    }
    const broad = outcome(rows, "broad", total);
    const full = outcome(rows, "full", total);
    const both = Array.from(broad.falls).filter(i => full.falls.has(i)).length;
    get("[data-both]").textContent = both;
    const unfinished = [0,1].map(i => sum(rows.map(pair => pair[i][5])));
    const mix = switched.size;
    const first = "Upper limit for qualifying replies in time in 2024, lower in 2025";
    const reverse = "Lower limit for qualifying replies in time in 2024, upper in 2025";
    const other = names.length - mix;
    const description = !mix ? first + " at all 39 bodies."
      : mix === names.length ? reverse + " at all 39 bodies."
      : mix === 1 && switched.has(archives) ? reverse + " at the Archives alone. The other 38 do the opposite."
      : reverse + " at " + mix + (mix === 1 ? " body." : " bodies.")
        + (other === 1 ? " The remaining body does the opposite." : " The other " + other + " do the opposite.");
    get("[data-choice]").textContent = description;
    get("[data-pending]").textContent = integer(unfinished[0]) + " unfinished cases count as meeting the deadline in 2024 and "
      + integer(unfinished[1]) + " in 2025.";
    const pair = rows[office];
    const body = names[office];
    const shown = body + " · Full grants and partial withholdings in time amount to "
      + integer(grants(pair[0],true)) + " of " + integer(sum(pair[0])) + " eligible requests in 2024 and "
      + integer(grants(pair[1],true)) + " of " + integer(sum(pair[1])) + " in 2025.";
    get("[data-body]").textContent = shown;
    get("[data-order]").textContent = switched.has(office)
      ? "Lower limit in 2024, upper in 2025." : "Upper limit in 2024, lower in 2025.";
    root.querySelectorAll(".return-sheet table").forEach((el,i) => sheet(el,body,pair[i]));
    const link = new URL("followup.html",location.href);
    if (mix) link.searchParams.set("reverse",Array.from(switched).sort((a,b) => a-b).join("."));
    if (pending.checked) link.searchParams.set("pending","extension");
    if (office !== archives) link.searchParams.set("office",select.value);
    link.hash = "possible-returns";
    get("[data-share]").href = link.href;
    if (announce) get('[role="status"]').textContent = shown + " Overall changes in percentage points. "
      + "Broader measure " + broad.delta + ". Full grants " + full.delta + ". " + both + " bodies fall on both.";
  }

  const params = new URLSearchParams(location.search);
  const ids = params.get("reverse")?.split(".") || [];
  const valid = v => /^(0|[1-9]\d?)$/.test(v) && Number(v) < names.length;
  if (ids.every(valid)) switched = new Set(ids.map(Number));
  if (valid(params.get("office"))) select.value = params.get("office");
  pending.checked = params.get("pending") === "extension";
  examples.forEach((button,i) => button.addEventListener("click",() => {choose(i); paint();}));
  pending.addEventListener("change",() => paint());
  select.addEventListener("change",() => paint());
  flip.addEventListener("click",() => {
    const index = Number(select.value);
    if (!switched.delete(index)) switched.add(index);
    paint();
  });
  get("[data-reset]").addEventListener("click",() => {
    choose(0);
    pending.checked = false;
    paint();
  });
  paint(false);
  root.querySelectorAll("[hidden]").forEach(el => el.hidden = false);
})();
