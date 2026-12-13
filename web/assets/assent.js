(() => {
  "use strict";
  const figure = document.getElementById("uncover");
  if (!figure) return;
  const checks = Array.from(figure.querySelectorAll('input[name="judge"]'));
  const seats = new Map(Array.from(figure.querySelectorAll("[data-judge]"), seat => [seat.dataset.judge, seat]));
  const descriptions = [
    "With all three agreements hidden, either side could still win. There are 27 possible assignments.",
    "With one agreement known, either side could still win. Nine assignments remain.",
    "With two agreements known, a majority for a remedy is impossible. Only one of three assignments gives enforcement a majority.",
    "All three agreements are known. Four judges prefer enforcement. This is the majority recorded in the judgment.",
  ];
  function show() {
    let n = 0;
    for (const input of checks) {
      seats.get(input.value).classList.toggle("absent", !input.checked);
      if (input.checked) n++;
    }
    figure.querySelector("[data-known]").textContent = (n + 1) + " for enforcement · 2 for a remedy · 1 open · " + (3 - n) + " unknown";
    figure.querySelector('[role="status"]').textContent = descriptions[n];
    for (const row of figure.querySelectorAll("[data-step]")) {
      row.toggleAttribute("data-current", Number(row.dataset.step) === n);
    }
  }
  checks.forEach(input => input.addEventListener("change", show));
  window.addEventListener("pageshow", show);
  show();
  figure.querySelector("fieldset").hidden = false;
})();
