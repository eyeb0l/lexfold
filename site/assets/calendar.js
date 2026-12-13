/* Use the checked rows verbatim. Dates are civil dates; the viewer's
   timezone, clocks and locale never decide which day is displayed. */
(() => {
  "use strict";
  const form = document.querySelector(".day-picker");
  const dates = JSON.parse(document.querySelector("#days").textContent);
  const byDate = new Map(dates.map((r, i) => [r[0], i]));
  const field = form.elements.day;
  const result = document.querySelector(".date-results");
  const status = document.querySelector(".date-answer");
  const steps = [...form.querySelectorAll("[data-step]")];
  const presets = [...form.querySelectorAll("[data-preset]")];
  const format = new Intl.DateTimeFormat("en-GB", {
    timeZone: "UTC", weekday:"short", day:"numeric", month:"short", year:"numeric"
  });
  const date = iso => new Date(iso + "T00:00:00Z");
  const label = iso => format.format(date(iso));
  const days = (a, b) => (date(b) - date(a)) / 86400000;
  const amount = n => n === 1 ? "one day" : n + " days";

  function update() {
    const index = byDate.get(field.value);
    for (const item of presets) item.setAttribute("aria-pressed",String(item.dataset.preset === field.value));
    steps[0].disabled = index === undefined || index === 0;
    steps[1].disabled = index === undefined || index === dates.length - 1;
    result.hidden = index === undefined;
    field.setAttribute("aria-invalid", String(result.hidden));
    if (result.hidden) {
      status.textContent = "Choose a date from 1 January 2025 to 30 September 2026.";
      return;
    }
    const r = dates[index];
    for (const cell of result.querySelectorAll("[data-day]")) cell.textContent = label(r[cell.dataset.day]);
    const delay = days(r[1], r[2]);
    const early = days(r[7],r[5]);
    const gap = Number(r[9]);
    result.querySelector("[data-post]").textContent = delay
      ? "The claim form is treated as served " + amount(delay) + " later than the ordinary document."
      : "The two postal rules give the same date here.";
    result.querySelector("[data-review]").textContent = early
      ? "A calendar restricted to England and Wales would put the last day " + amount(early) + " too early."
      : "On this occasion the two calendars produce the same last day.";
    const special = result.querySelector("[data-special]");
    special.hidden = r[8] === r[5];
    special.textContent = special.hidden ? "" : "Remove only Scotland’s extra holiday on 15 June 2026 and the last day becomes " + label(r[8]) + ".";
    result.querySelector("[data-gap]").textContent = gap
      ? "For " + amount(gap) + " after the deadline the total stays at 40. The council is already late."
      : "The next calendar day is also the next working day. The total moves on immediately.";
    const strip = result.querySelector(".day-run");
    strip.replaceChildren();
    for (let i = 0; i <= gap + 1; i++) {
      const current = date(r[5]);
      current.setUTCDate(current.getUTCDate() + i);
      const item = document.createElement("li");
      const day = document.createElement("time");
      day.dateTime = current.toISOString().slice(0, 10);
      day.textContent = format.format(current);
      const span = document.createElement("span");
      span.textContent = i === 0 ? "40 · Last day" : i <= gap ? "40 · Late" : "41 · Late";
      item.append(day, span);
      strip.append(item);
    }
    status.textContent = "Start on " + label(r[0]) + ". The review period ends on " + label(r[5]) + ".";
  }
  form.addEventListener("submit", e => {e.preventDefault(); update();});
  field.addEventListener("input", update);
  field.addEventListener("change", update);
  for (const button of steps) button.addEventListener("click", () => {
    const row = dates[byDate.get(field.value) + Number(button.dataset.step)];
    if (row) { field.value = row[0]; update(); }
  });
  for (const button of presets) button.addEventListener("click", () => {
    field.value = button.dataset.preset;
    update();
  });
  const initial = new URLSearchParams(location.search).get("date");
  if (initial !== null) field.value = byDate.has(initial) ? initial : "";
  update();
  document.querySelector(".day-fallback").hidden = true;
  form.hidden = false;
})();
