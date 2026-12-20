(() => {
  "use strict";
  const root = document.querySelector("#five-flats");
  const cases = JSON.parse(root.dataset.cases);
  const gaps = JSON.parse(root.dataset.gaps);
  const form = root.querySelector("form");
  const fields = [...form.querySelectorAll("select")];
  const flats = [...root.querySelectorAll(".counted-flats > div")];
  const [headline, members, invitations] = root.querySelector('[role="status"]').children;

  function either(parts) {
    if (parts.length < 3) return parts.join(" or ");
    return parts.slice(0, -1).join(", ") + " or " + parts.at(-1);
  }

  function outcomes(row) {
    const list = document.createElement("ul");
    for (const group of row.pass_if) {
      const item = document.createElement("li");
      const names = [...group];
      const who = names.length === 1 ? group + " is a member"
        : names.slice(0, -1).join(", ") + " and " + names.at(-1) + " are members";
      item.textContent = "Enough if " + who + ".";
      list.append(item);
    }
    for (const group of row.fail_if) {
      const item = document.createElement("li");
      const who = group.length === 1 ? group + " is not a member"
        : "neither " + [...group].join(" nor ") + " is a member";
      item.textContent = "Too few if " + who + ".";
      list.append(item);
    }
    members.replaceChildren(list);
  }

  function update() {
    const key = fields.map(f => f.selectedOptions[0].dataset.member).join("");
    const row = cases[key] || gaps[key];
    flats.forEach((flat, i) => {
      const credit = row.credit[i];
      flat.classList.toggle("credited", credit === true);
      flat.classList.toggle("uncertain", credit === null);
      flat.querySelector("small").textContent = credit === null ? "Unclear" : credit ? "Counts" : "Does not count";
    });
    if (row.counts) {
      const decision = row.membership === null ? "The threshold depends on the missing evidence."
        : row.membership ? "Membership threshold met in every case." : "Membership falls short in every case.";
      headline.textContent = "Three flats are needed. The possible " + (row.counts.length === 1 ? "count is " : "counts are ") + either(row.counts) + ". " + decision;
      if (row.membership === null) outcomes(row);
      else members.textContent = "The missing records cannot change this threshold decision.";
    } else {
      const needed = ["Three more needed.", "Two more needed.", "One more needed."];
      const count = row.represented === 1 ? "flats counts" : "flats count";
      headline.textContent = row.represented + " of 5 " + count + ". " +
        (row.membership ? "Membership threshold met." : needed[row.represented]);
      members.textContent = row.people + (row.people === 1 ? " member." : " members.") +
        (row.partial ? " Flat 3 needs both B and C." : "");
    }
    const failures = fields.filter(f => ["late", "omitted"].includes(f.value));
    invitations.textContent = failures.length
      ? failures.map(f => f.name + (f.value === "late" ? " was invited late." : " was not invited.")).join(" ")
      : fields.some(f => f.value === "in time") ? "Invitations in time for everyone who needed one."
      : "No invitations needed on these facts.";
  }

  form.addEventListener("change", update);
  form.addEventListener("reset", () => requestAnimationFrame(update));
  window.addEventListener("pageshow", update);
  update();
  form.hidden = false;
})();
