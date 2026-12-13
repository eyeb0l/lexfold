/* The page works with exact integers. It never rounds a percentage or
   infers a statutory input from a person's income, purchases or dates. */
(() => {
  "use strict";
  const pounds = amount => (amount < 0n ? "−" : "") + "£" + (abs(amount) / 100n).toLocaleString("en-GB")
    + "." + String(abs(amount) % 100n).padStart(2, "0");
  const abs = n => n < 0n ? -n : n;
  const money = text => {
    const value = text.trim().replace(/^£\s*/, "");
    if (!/^(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?$/.test(value) || value.length > 45) return null;
    const [whole, pence = ""] = value.replaceAll(",", "").split(".");
    return 100n * BigInt(whole) + BigInt(pence.padEnd(2, "0"));
  };
  const integer = text => /^\d{1,30}$/.test(text.trim()) ? BigInt(text.trim()) : null;
  const day = n => "Day " + n;
  const pass = b => b ? "Meets" : "Misses";
  function describe(dl, pairs) {
    dl.replaceChildren();
    for (const [label, value] of pairs) {
      const dt = document.createElement("dt");
      dt.textContent = label;
      const dd = document.createElement("dd");
      dd.textContent = value;
      dl.append(dt, dd);
    }
  }
  function tax(fields) {
    const assessed = money(fields.assessed.value);
    const deducted = money(fields.deducted.value);
    if (assessed === null || deducted === null) {
      return {result:"Check the amounts", reason:"Use non-negative pounds with up to two decimal places, for example 4,000.01."};
    }
    const difference = assessed - deducted;
    const cash = difference >= 100000n;
    const share = difference > 0n && 5n*difference >= assessed;
    const ok = cash && share;
    const meets = result => result ? "✓ Continues" : "Stops";
    return {
      result: ok ? "Both thresholds met" : "Thresholds not met",
      reason: difference <= 0n ? "There is no positive excess to test." :
        "The excess must reach £1,000 and five times the excess must reach the assessment.",
      workings: [
        ["Assessment less deductions",pounds(difference)],
        ["Minimum of £1,000",pass(cash)],
        ["Five times the difference",pounds(5n*difference)],
        ["Minimum of one fifth",difference > 0n ? pass(share) : "No positive excess"],
      ],
      alternatives: [
        ["Exclude deductions of exactly 80%", meets(cash && 5n*deducted < 4n*assessed)],
        ["Test the assessment against £1,000", meets(assessed >= 100000n && share)],
        ["Apply the Stage 13 formula", meets(cash && share)],
        ["Follow the explanatory cells literally", meets(cash && assessed !== 5n*difference)]
      ]
    };
  }

  function repair(fields) {
    const limit = integer(fields.limit.value);
    const request = integer(fields.request.value);
    const receipt = integer(fields.receipt.value);
    const pending = fields.receipt.value.trim() === "";
    if (limit === null || request === null || (!pending && receipt === null)) {
      return {result:"Check the days",reason:"Use whole numbers. Only the day of receipt can be left blank."};
    }
    if (request < 1n || request > limit || limit > 30n || (!pending && receipt < request)) {
      return {result:"Outside the model",reason:"Choose a period of 1 to 30 days and a request within it. Receipt cannot precede the request."};
    }
    if (pending) return {result:"Waiting for receipt", reason:"The end of the waiting period is unknown. No deadline is calculated."};
    const pause = receipt - request + 1n;
    const extended = limit + pause;
    const minimum = receipt + 7n;
    return {
      result: day(extended > minimum ? extended : minimum),
      reason: extended === minimum ? "The two dates coincide." : extended > minimum
        ? "Extending the original period gives more time. Both ends of the wait count."
        : "The seven days after receipt give more time than extending the original period.",
      workings: [
        ["Days on hold, including both endpoints", String(pause)],
        ["Original period plus the wait", day(extended)],
        ["Seven days after receipt", day(minimum)]
      ]
    };
  }

  for (const form of document.querySelectorAll("[data-rule]")) {
    const fields = form.elements;
    const choice = fields.example;
    const rival = form.querySelector(".rivals");
    function draw() {
      const data = form.dataset.rule === "tax" ? tax(fields) : repair(fields);
      form.querySelector("[data-result]").textContent = data.result;
      form.querySelector(".answer [data-reason]").textContent = choice.selectedOptions[0]?.dataset.reason || data.reason;
      describe(form.querySelector(".workings"), data.workings || []);
      if (rival) {
        rival.hidden = !data.alternatives;
        describe(rival.querySelector("dl"), data.alternatives || []);
      }
    }
    function selectExample() {
      const values = choice.selectedOptions[0]?.dataset.inputs;
      if (values) for (const [key,value] of Object.entries(JSON.parse(values))) {
        fields[key].value = value === null ? "" : form.dataset.rule === "tax"
          ? pounds(BigInt(value)).substring(1) : String(value);
      }
      draw();
    }
    choice.addEventListener("change", selectExample);
    for (const input of form.querySelectorAll("input")) {
      input.addEventListener("input", () => {choice.value = "custom"; draw();});
    }
    form.addEventListener("submit", event => {event.preventDefault();draw();});
    form.addEventListener("reset", () => requestAnimationFrame(selectExample));
    selectExample();
    // Only apply a fully specified example. Never write a reader’s own
    // financial details or dates into the address bar or browser history.
    const params = new URLSearchParams(location.search);
    const inputs = [...form.querySelectorAll("input")];
    if (inputs.every(input => params.has(input.name))) {
      choice.value = "custom";
      for (const input of inputs) input.value = params.get(input.name);
      draw();
    }
    form.hidden = false;
  }
})();
