/* History.view in the published model tests two dates, both inclusive. */
(() => {
  "use strict";
  const form = document.getElementById("account-dates");
  const events = form.elements.events;
  const sources = form.elements.sources;
  if (events.type !== "date" || sources.type !== "date") return;
  const out = form.querySelector("[role=status]");
  const rows = [...document.querySelectorAll(".account-list li")];
  const params = new URLSearchParams(location.search);
  const dates = [events, sources];
  for (const field of dates) {
    if (params.has(field.name)) field.value = params.get(field.name);
  }

  function compute(save) {
    const valid = dates.every(field => field.validity.valid);
    let hadHappened = 0, supported = 0;
    for (const row of rows) {
      const happened = valid && row.dataset.occurred <= events.value;
      const dated = valid && row.dataset.witness <= sources.value;
      hadHappened += Number(happened);
      supported += Number(happened && dated);
      row.querySelector(".date-status").textContent = !valid ? "Check dates"
        : !happened ? "Later event" : !dated ? "Later account" : "Included";
      row.classList.toggle("late-account", happened && !dated);
      row.classList.toggle("received", happened && dated);
    }
    out.textContent = valid
      ? supported + " of " + hadHappened + " events within your first date have an account within your second date."
      : "Choose two valid dates no later than 13 December 2026.";
    if (!save || !valid) return;
    const url = new URL(location.href);
    for (const field of dates) {
      if (field.value === field.defaultValue) url.searchParams.delete(field.name);
      else url.searchParams.set(field.name, field.value);
    }
    url.hash = "dates";
    try { history.replaceState(null, "", url); } catch {}
  }
  form.addEventListener("input", () => compute(true));
  form.addEventListener("submit", e => { e.preventDefault(); compute(true); });
  for (const button of form.querySelectorAll("[data-when]")) {
    button.addEventListener("click", () => {
      events.value = button.dataset.when === "all" ? events.max : events.defaultValue;
      sources.value = button.dataset.when === "baseline" ? sources.defaultValue : sources.max;
      compute(true);
    });
  }
  compute(false);
  form.hidden = false;
})();
