/* Use calendar days in UTC. Read the same dates and pairs as the static list. */
(() => {
  "use strict";
  const root = document.querySelector("#calendar");
  const picker = root.querySelector("#case-picker");
  const slider = root.querySelector("#file-day");
  const selection = root.querySelector("#chosen-day");
  const result = root.querySelector("#date-result");
  const list = root.querySelector("#cited-list");
  const start = root.querySelector('[data-day="start"]');
  const end = root.querySelector('[data-day="end"]');
  const week = root.querySelector('[data-day="week"]');
  const next = root.querySelector('[data-day="next"]');
  const params = new URLSearchParams(location.search);
  const day = 86400000;
  const fmt = new Intl.DateTimeFormat("en-GB", {day:"numeric", month:"long", year:"numeric", timeZone:"UTC"});
  const parse = value => Date.parse(value + "T00:00:00Z") / day;
  const format = n => fmt.format(n * day);
  const catalogue = new Map();
  for (const row of document.querySelectorAll("#judgment-pairs>details")) {
    const key = row.dataset.source;
    if (!catalogue.has(key)) catalogue.set(key, []);
    catalogue.get(key).push({id:row.id, date:parse(row.dataset.day), title:row.querySelector("[data-other]").textContent});
  }
  let first, last, items;

  function move(to, save=true) {
    const point = Math.min(last, Math.max(first, to));
    slider.value = point - first;
    slider.setAttribute("aria-valuetext", format(point));
    selection.textContent = format(point);
    const count = items.filter(i => i.date <= point).length;
    result.textContent = count + " of " + items.length + " delivered by " + format(point);
    for (const item of items) {
      item.label.textContent = format(item.date) + " · " + (item.date <= point ? "Delivered" : "Still to come");
      item.li.classList.toggle("delivered", item.date <= point);
    }
    // Keep focus after the last step. The same control then returns to the first day.
    next.firstChild.textContent = count < items.length ? "Next judgment " : "Back to the hearing ";
    if (save) {
      const url = new URL(location.href);
      url.searchParams.set("case", picker.value);
      url.searchParams.set("day", String(point - first));
      url.hash = "calendar";
      try { history.replaceState(null, "", url); } catch {}
    }
  }

  function choose(initial=false) {
    const data = picker.selectedOptions[0].dataset;
    first = parse(data.end);
    last = parse(data.reasons);
    slider.max = last - first;
    start.querySelector("span").textContent = format(first);
    end.querySelector("span").textContent = format(last);
    week.hidden = last - first < 7;
    root.querySelector("#chosen-source").href = "decisions.html#uksc-" + picker.value;
    items = catalogue.get(picker.value).sort((a,b) => a.date - b.date);
    next.hidden = items.every(i => i.date <= first);
    list.replaceChildren();
    for (const item of items) {
      const link = document.createElement("a");
      link.href = "#" + item.id;
      link.textContent = item.title;
      item.label = document.createElement("small");
      item.li = document.createElement("li");
      item.li.append(link, item.label);
      list.append(item.li);
    }
    const same = items.some(i => i.date === first);
    root.querySelector("[data-day-note]").textContent =
      (same ? "The cited decision falls on the hearing day. The order is unknown. " : "") +
      "Only judgments in this collection. A date includes the whole day.";
    const offset = initial && /^[0-9]{1,4}$/.test(params.get("day")) ? Number(params.get("day")) : 0;
    move(first + offset, !initial);
  }
  if (catalogue.has(params.get("case"))) picker.value = params.get("case");
  picker.addEventListener("change", () => choose());
  slider.addEventListener("input", () => move(first + Number(slider.value), false));
  slider.addEventListener("change", () => move(first + Number(slider.value)));
  start.addEventListener("click", () => move(first));
  end.addEventListener("click", () => move(last));
  week.addEventListener("click", () => move(last-7));
  next.addEventListener("click", () => move(items.find(i => i.date > first + Number(slider.value))?.date ?? first));
  choose(true);
  for (const el of root.querySelectorAll("[data-time-choice]")) el.hidden = false;
})();
