(() => {
  "use strict";
  const figure = document.getElementById("nine-possibilities");
  if (!figure) return;
  const cell = [...figure.querySelectorAll("td")];
  const examples = [...figure.querySelectorAll("fieldset input")];
  const source = figure.querySelector("[name=series]");
  const ordinary = figure.querySelector("[name=ordinary]");
  const consistent = figure.querySelector("[name=consistent]");
  const status = figure.querySelector("[role=status]");

  // A rule supplies one bit per square, reading across the table.
  const rules = Array.from({length:2 ** cell.length}, (_,bits) =>
    cell.map((_,i) => (bits >> i) & 1));
  const ordered = rules.filter(rule => rule.every((value,i) =>
    (!value || i % 3 === 2 || rule[i+1]) && (!value || i >= 6 || rule[i+3])));

  function refresh() {
    const revised = source.value === "revised";
    figure.querySelector("fieldset").hidden = revised;
    const counts = cell.map(({dataset:d}) =>
      +(revised ? d.revised : d.plain) + (ordinary.checked ? 0 : +(revised ? d.reductions : d.claims)));
    if (!revised) for (const box of examples) if (box.checked) counts[+box.value]++;
    const series = consistent.checked ? ordered : rules;
    const matches = series.filter(rule => rule.every((value,i) =>
      !counts[i] || value === +cell[i].dataset.due));
    cell.forEach((td,i) => {
      const count = counts[i];
      const open = matches.some(rule => rule[i] !== matches[0][i]);
      td.className = count ? "" : open ? "untried" : "inferred";
      td.querySelector("strong").textContent = open ? "Open" : matches[0][i] ? "Yes" : "No";
      td.querySelector("span").textContent = count || open ?
        count + (count === 1 ? " test" : " tests") : "Inferred";
    });
    const wrong = matches.length - 1;
    const conclusion = wrong ? (wrong === 1 ? "One rule" : wrong + " rules") +
      " would give a wrong answer elsewhere in the table." : counts.includes(0) ?
      "The assumption settles the untested answers." : "Every combination has a test.";
    status.textContent = counts.filter(Boolean).length + " of 9 combinations tested. " +
      matches.length + " of " + series.length + " rules " + (wrong ? "fit" : "fits") +
      " the answers. " + conclusion;
  }

  figure.querySelector("button").addEventListener("click", () => {
    source.value = "original";
    for (const box of figure.querySelectorAll("input")) box.checked = false;
    refresh();
  });
  figure.addEventListener("change", refresh);
  for (const controls of figure.querySelectorAll("[hidden]")) controls.hidden = false;
  refresh();
})();
