/* Select precomputed, cited cases. Without script each case is a disclosure. */
(() => {
  const figure = document.querySelector("[data-tax]");
  if (!figure) return;
  const panels = [...figure.querySelectorAll(".tax-item")];
  const controls = figure.querySelector(".tax-control");
  const options = [...controls.querySelectorAll("input[type=checkbox]")];
  const select = controls.querySelector("select");
  const field = select ? "history" : "known";
  const current = new URL(location.href).searchParams.get(field);
  if (panels.some(panel => panel.dataset.value === current)) {
    if (select) select.value = current;
    else options.forEach((option, n) => option.checked = current[n] === "1");
  }
  function show(change) {
    const key = select ? select.value : options.map(option => Number(option.checked)).join("");
    const item = panels.find(panel => panel.dataset.value === key);
    if (!item) return;
    for (const panel of panels) {
      panel.hidden = panel !== item;
      panel.open = panel === item;
    }
    if (!change) return;
    const status = figure.querySelector("[role=status]");
    status.textContent = select
      ? "Qualifying expenditure before and after the change. " +
        [...item.querySelectorAll(".tax-answer td")].map(cell => cell.textContent).join(", ") + "."
      : "Possible amount. " + item.querySelector(".tax-result").textContent + ".";
    const url = new URL(location.href);
    url.searchParams.set(field, key);
    try { history.replaceState(null, "", url); } catch {}
  }
  show(false);
  controls.hidden = false;
  figure.classList.add("tax-live");
  controls.addEventListener("change", () => show(true));
  addEventListener("pageshow", () => show(false));
})();
