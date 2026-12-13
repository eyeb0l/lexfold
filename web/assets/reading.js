/* Each possible selection is a row of the published comparison. */
(() => {
  "use strict";
  const panel = document.querySelector(".try-case");
  const rows = JSON.parse(panel.dataset.rows);
  const result = panel.querySelector("[data-result]");
  const why = panel.querySelector("[data-why]");
  const buttons = panel.querySelectorAll("[data-value]");
  const fields = [...panel.querySelectorAll("input,select")];
  const cottage = panel.id === "cottage";
  const answers = { Y: "Yes", N: "No", "?": "Open" };
  const labels = { neither: "neither reading", split: "B only", both: "both readings" };

  function belief(state, options) {
    panel.querySelectorAll(".belief-years span").forEach((cell, i) => {
      const value = state[i === 0 ? 0 : i === 10 ? 2 : 1];
      cell.dataset.value = value;
      cell.textContent = value === "?" ? "?" : String(i + 1);
    });
    result.textContent = options.length === 1
      ? {neither: "Neither reading passes.", split: "Only B passes.", both: "Both readings pass."}[options[0]]
      : options.length === 3 ? "All three outcomes are possible."
      : "Either " + options.map(option => labels[option]).join(" or ") + " could pass.";
    why.textContent = {
      "neither": "No ten consecutive years qualify, even if every unknown year is filled in favourably.",
      "both": "The last ten years qualify. The first year makes no difference here.",
      "split": "Only the first ten years qualify. The last year separates A from B.",
      "neither,both": "The readings must agree. If the middle nine qualify, the final year completes both. Otherwise neither can pass.",
      "split,both": "B passes on the first ten years. The final year decides A.",
      "neither,split": "A fails in the final year. Only the first ten could still qualify for B.",
      "neither,split,both": "All three outcomes remain possible. A can never pass alone because the final ten years also count under B.",
    }[options.join(",")];
  }

  function passages([count, values, reserved, rejected]) {
    result.textContent = count + " of 64 answer sheets fit.";
    why.textContent = (reserved
      ? "The court expressly reserved its view about P."
      : "The selected passages contain no express reservation about P.") +
      (rejected ? " The express overruling is present." : " Neither express statement of overruling is present.");
    panel.querySelectorAll("[data-answer]").forEach((cell, i) => {
      cell.textContent = answers[values[i]];
      cell.dataset.value = values[i];
    });
  }

  function update(preset) {
    if (preset && Object.hasOwn(rows, preset)) fields.forEach((input, i) => {
      if (cottage) input.value = preset[i];
      else input.checked = preset[i] === "1";
    });
    const selected = fields.map(field => cottage ? field.value : field.checked ? "1" : "0").join("");
    for (const button of buttons) button.setAttribute("aria-pressed", String(button.dataset.value === selected));
    if (cottage) belief(selected, rows[selected]);
    else passages(rows[selected]);
    panel.hidden = false;
  }

  panel.addEventListener("change", () => update());
  for (const button of buttons) button.addEventListener("click", () => update(button.dataset.value));
  update(new URLSearchParams(location.search).get(cottage ? "belief" : "keep"));
})();
