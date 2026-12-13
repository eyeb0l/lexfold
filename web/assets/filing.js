/* Four combinations of dates, eighteen worked histories, and a finite elimination exercise.
   The questions and answers are all present in the file without scripting. */
(() => {
  const get = key => new URL(location.href).searchParams.get(key);
  const save = (key, value) => {
    const url = new URL(location.href);
    if (value) url.searchParams.set(key, value);
    else url.searchParams.delete(key);
    try { history.replaceState(null, "", url); } catch {}
  };
  const inputs = container => [...container.querySelectorAll("input[type=radio]")];
  const choices = box => inputs(box).filter(e => e.checked).map(e => e.value);
  for (const box of document.querySelectorAll("[data-choice]")) {
    const name = box.dataset.choice;
    const panels = [...box.querySelectorAll("[data-option]")];
    const controls = box.querySelector(".expiry-options,.history-select");
    const select = box.querySelector("select");
    const key = get(name);
    if (panels.some(e => e.dataset.option === key)) {
      if (select) select.value = key;
      else inputs(box).forEach(e => e.checked = key.split("-").includes(e.value));
    }
    function show(change) {
      const chosen = select ? select.value : choices(box).join("-");
      const current = panels.find(e => e.dataset.option === chosen);
      if (!current) return;
      panels.forEach(e => {
        e.hidden = e !== current;
        if (e.tagName === "DETAILS") e.open = e === current;
      });
      if (!select) box.querySelector("[data-filing-day]").textContent = chosen.split("-")[1] + " Mar 2025";
      if (!change) return;
      save(name, chosen);
      box.querySelector("[role=status]").textContent =
        [...current.querySelectorAll(".filing-rule,.filing-verdict,.filing-why")].map(n => n.textContent).join(". ");
    }
    show(false);
    controls.hidden = false;
    box.classList.add("choices-live");
    controls.addEventListener("change", () => show(true));
    addEventListener("pageshow", () => show(false));
  }

  const exercise = document.querySelector("[data-checks]");
  if (!exercise) return;
  const rows = [...exercise.querySelectorAll("[data-answers]")];
  const panel = exercise.querySelector(".try-filing");
  function choose(query) {
    if (!/^[-01]{3}$/.test(query)) return;
    panel.querySelectorAll("fieldset").forEach((group, i) => {
      inputs(group).forEach(e => e.checked = e.value === query[i]);
    });
  }
  function update(change) {
    const answers = choices(panel);
    const all = answers.every(a => a === "-");
    const candidates = [];
    for (const row of rows) {
      const matches = answers.every((a, i) => a === "-" || row.dataset.answers[i] === a);
      const note = row.querySelector(".check-fit");
      if (matches) candidates.push(row.querySelector("th").firstChild.textContent);
      row.classList.toggle("fits", matches && !all);
      note.textContent = matches ? "Fits" : "Ruled out";
      note.hidden = all;
    }
    const n = candidates.length;
    const label = n === 0 ? "No check fits. Look for another rule or a different fact."
      : n === 1 ? "One check fits. " + candidates[0] + "."
      : n + " checks are possible.";
    panel.querySelector("[role=status]").textContent = label;
    if (change) save("answers", all ? null : answers.join(""));
  }
  choose(get("answers") || "---");
  update(false);
  panel.hidden = false;
  panel.addEventListener("change", () => update(true));
  panel.querySelector("button").addEventListener("click", () => {
    choose("---");
    update(true);
  });
  addEventListener("pageshow", () => update(false));
})();
