/* Narrow slice of Savings.answer. The exercise fixes the as-of date after
   both commencements, sets determination to absent, and varies settlement. */
(() => {
  "use strict";
  const form = document.querySelector("#settlement");
  const date = form.elements.settled;
  if (date.type !== "date") return;
  const result = form.querySelector("[role=status]");
  const cutoffs = [["Scotland","2009-06-17","17 June 2009"],["Northern Ireland","2011-12-14","14 December 2011"]];
  function update() {
    if (!date.validity.valid || !date.value) {
      result.textContent = "Enter a complete settlement date no later than 1 January 2025.";
      return;
    }
    const dl = document.createElement("dl");
    for (const [jurisdiction, first, printed] of cutoffs) {
      const dt = document.createElement("dt");
      dt.textContent = jurisdiction;
      const dd = document.createElement("dd");
      dd.textContent = date.value < first
        ? "Within the exception. Settled before " + printed + "."
        : "Outside the exception. Settled on or after " + printed + ".";
      dl.append(dt,dd);
    }
    result.replaceChildren(dl);
  }
  form.addEventListener("input", update);
  form.addEventListener("submit", e => { e.preventDefault(); update(); });
  update();
  form.hidden = false;
})();
