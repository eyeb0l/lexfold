(() => {
  "use strict";
  const byId = id => document.getElementById(id);
  const part = (root, key) => root.querySelector("[data-" + key + "]");
  function join(parts, word = "and") {
    if (parts.length < 2) return parts.join("");
    return parts.slice(0, -1).join(", ") + " " + word + " " + parts.at(-1);
  }

  // Each new answer is assigned once, even if several flats share it.
  // There are at most eight missing answers in these fixed examples.
  function resolve(sheet, controls) {
    const missing = controls.filter(f => f.value === "?").map(f => f.name);
    const fixed = controls.filter(f => f.value === "yes").map(f => f.name);
    const rows = sheet.rows.map(() => new Set());
    const totals = new Set(), success = [], failure = [], groups = new Set();
    for (let mask = 0; mask < 2 ** missing.length; mask++) {
      const yes = new Set(fixed);
      missing.forEach((name, i) => { if (mask & (1 << i)) yes.add(name); });
      let n = 0;
      sheet.rows.forEach((row, i) => {
        const included = row.requires.length > 0 && row.requires.every(k => yes.has(k));
        rows[i].add(included);
        if (included) n++;
      });
      totals.add(n);
      if (n >= sheet.required) success.push(missing.filter(k => yes.has(k)));
      else failure.push(missing.filter(k => !yes.has(k)));
      if (sheet.groups === 2 && sheet.qualifying > 2 && controls.every(f => !f.name.includes("/"))) {
        groups.add(controls.every(f => yes.has(f.name)));
      }
    }
    // Each passing assignment tests the listed yes answers against no on
    // every other gap. Reverse this for failures. Keep only minimal sets.
    function minimal(sets) {
      const found = [];
      for (const terms of sets.sort((a, b) => a.length - b.length)) {
        if (!found.some(prev => prev.every(name => terms.includes(name)))) found.push(terms);
      }
      return found;
    }
    const settled = !success.length || !failure.length;
    return {
      counts: [...totals].sort((a, b) => a - b),
      credit: rows.map(r => r.size > 1 ? null : r.has(true)),
      result: settled ? success.length > 0 : null, groups,
      pass: settled ? [] : minimal(success), fail: settled ? [] : minimal(failure)
    };
  }

  const root = byId("which-flats");
  const examples = JSON.parse(root.dataset.arrangements);
  const form = root.querySelector("form");
  const arrangement = form.elements.arrangement;
  const coverage = part(root, "coverage");
  const blocks = root.querySelector(".counted-flats");
  const follow = part(root, "follow");
  const labels = new Map();
  const controls = [];
  function setup() {
    const item = examples[arrangement.value], sheet = item.sheet;
    part(root, "situation").textContent = item.facts;
    part(root, "question").textContent = item.question;
    labels.clear();
    controls.length = 0;
    form.querySelectorAll("fieldset label").forEach(el => el.remove());
    follow.open = false;
    coverage.hidden = !item.order.some(k => k.includes("/"));
    for (const key of item.order) {
      const [person, interest] = key.split("/");
      const row = document.createElement("label");
      const name = document.createElement("span");
      const nums = sheet.rows.filter(r => r.requires.includes(key)).map(r => String(r.flat));
      const flats = nums.length === sheet.rows.length ? "all " + nums.length + " flats"
        : (nums.length === 1 ? "flat " : "flats ") + join(nums);
      const marker = document.createElement("b");
      marker.textContent = person;
      name.append(marker, " " + (interest ? interest + " · " : "") + flats);
      labels.set(key, interest ? person + " for " + flats : person + "’s membership");
      const select = document.createElement("select");
      select.name = key;
      for (const [value, label] of [["yes", "Yes"], ["no", "No"], ["?", "Unclear"]]) {
        select.add(new Option(label, value));
      }
      select.value = sheet.facts[key] === null ? "?" : sheet.facts[key] ? "yes" : "no";
      controls.push(select);
      row.append(name, select);
      (interest ? coverage : part(root, "members")).append(row);
    }
    const building = part(root, "building");
    building.textContent = sheet.qualifying + " of " + sheet.rows.length + " flats have a qualifying tenant. "
      + "The numerical building test " + (sheet.building ? "passes" : "fails")
      + " (" + sheet.building_minimum + " needed).";
    building.classList.toggle("shortfall", !sheet.building);
    blocks.replaceChildren(...sheet.rows.map(r => {
      const div = document.createElement("div");
      const number = document.createElement("span"), holders = document.createElement("strong");
      number.textContent = "Flat " + r.flat;
      holders.textContent = join(r.people) || "No qualifying tenant";
      div.append(number, holders, document.createElement("small"));
      return div;
    }));
    display();
  }

  function display() {
    const sheet = examples[arrangement.value].sheet;
    const {counts, credit, result, groups, pass, fail} = resolve(sheet, controls);
    credit.forEach((status, i) => {
      const flat = blocks.children[i];
      flat.classList.toggle("credited", status === true);
      flat.classList.toggle("uncertain", status === null);
      flat.lastElementChild.textContent = status === null ? "Unclear" : status ? "Counts" : "Does not count";
    });
    part(root, "count").textContent = counts.length === 1
      ? counts[0] === 1 ? "1 flat counts." : counts[0] + " flats count."
      : join(counts, "or") + " flats can count.";
    const depends = [...new Set(pass.flat())];
    const condition = result === null ? "The answer depends on " + join(depends.map(k => labels.get(k))) + "."
      : result ? "The membership threshold is met." : "The membership count falls short.";
    part(root, "threshold").textContent = "Section 79(" + sheet.branch + ") requires "
      + (sheet.branch === 4 ? "both holdings" : sheet.required) + ". " + condition
      + (sheet.building ? "" : " The building still fails the numerical test.");
    const alternate = part(root, "alternative");
    alternate.hidden = !groups.size;
    alternate.textContent = groups.size ? "If “only two” meant the two distinct groups, both would have to join. "
      + (groups.size > 1 ? "That result is uncertain." : groups.has(true) ? "Both have joined." : "That test fails.") : "";
    for (const [name, sets] of [["pass", pass], ["fail", fail]]) {
      part(root, name).replaceChildren(...sets.map(group => {
        const li = document.createElement("li");
        li.textContent = join(group.map(k => labels.get(k)));
        return li;
      }));
    }
    follow.hidden = result !== null;
  }
  form.addEventListener("change", e => { if (e.target === arrangement) setup(); else display(); });
  form.addEventListener("reset", e => { e.preventDefault(); setup(); });
  setup();
  form.hidden = false;

  const wave = byId("invitation-dates"), invitations = wave.querySelector("form");
  const records = JSON.parse(wave.dataset.records);
  function updateDates() {
    const fields = invitations.elements;
    const r = records[[fields.history.value, fields.c.value, fields.d.value].join("/")];
    part(wave, "membership").textContent = r.membership
      ? "3 of 5 flats count. Threshold met." : "2 of 5 flats count. One more needed.";
    const recipients = r.owed.length ? "At the invitation stage, invite " + join(r.owed) + "."
      : "Nobody needs an invitation at the outset.";
    const later = r.owed.length > r.required.length
      ? " By the claim date C has " + (r.at_claim ? "joined." : "agreed but has no entry.") : "";
    part(wave, "at-start").textContent = recipients + later;
    const outcome = [];
    if (r.state === "none") outcome.push("No invitation period to measure at the claim date.");
    else outcome.push("At the claim, check " + join(r.required) + ".");
    if (r.missing.length) outcome.push("Missing invitation for " + join(r.missing) + ". No complete interval.");
    if (r.late.length) outcome.push("Only 13 days for " + join(r.late) + ". Too short.");
    if (r.state === "met") outcome.push("The last required invitation was given " + r.elapsed + " days before the claim. Interval met.");
    part(wave, "at-claim").textContent = outcome.join(" ");
  }
  invitations.addEventListener("change", updateDates);
  // A trusted reset click can run a microtask before the browser restores
  // the controls. Read the restored values after the default action.
  invitations.addEventListener("reset", () => setTimeout(updateDates, 0));
  updateDates();
  invitations.hidden = false;

  const defaults = byId("default-dates"), application = defaults.querySelector("form");
  const applications = JSON.parse(defaults.dataset.defaults);
  const [duration, decision] = defaults.querySelector("[role=status]").children;
  function updateDefault() {
    const r = applications[application.elements.application.value];
    duration.textContent = r.elapsed === null ? "No prior demand." : r.elapsed + " days since the demand.";
    if (r.conditions) decision.textContent = "The stated conditions for applying are met. The tribunal may still refuse an order.";
    else if (r.elapsed === null) decision.textContent = "The time to put the default right has not started.";
    else if (!r.interval) decision.textContent = "Too early. More than 14 days must pass without correction.";
    else if (!r.outstanding) decision.textContent = "The default has already been put right.";
    else decision.textContent = "The applicant has no interest on these facts.";
  }
  application.addEventListener("change", updateDefault);
  updateDefault();
  application.hidden = false;
})();
