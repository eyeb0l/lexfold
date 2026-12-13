/* The publisher validates the entire tree. Each choice narrows the same twelve rules. */
(() => {
  const panel = document.querySelector("#conversion-exercise");
  if (!panel) return;
  const steps = JSON.parse(panel.dataset.branches);
  const interview = panel.querySelector(".film-interview");
  const prompt = panel.querySelector(".film-focus");
  const back = panel.querySelector("[data-back]");
  const clear = panel.querySelector("[data-clear]");
  const log = panel.querySelector(".film-record");
  const query = new URL(location.href).searchParams.get("answers");
  let path = query && Object.hasOwn(steps, query) ? query : "";

  function display(next, move) {
    const step = steps[next];
    const end = Boolean(step.rule);
    const outcome = end ? "Only one check fits" : step.count + " checks left";
    panel.querySelector("#film-progress").textContent =
      (end ? next.length + " answers" : "Question " + (next.length + 1) + " of up to 4") + " · " + outcome;
    panel.querySelector("#film-title").textContent =
      end ? "Your answers fit check " + step.rule : "Would file " + step.letter + " pass?";
    panel.querySelectorAll("[data-film]").forEach(row => row.hidden = row.dataset.film !== step.letter);
    panel.querySelectorAll("[data-rule]").forEach(row => row.hidden = row.dataset.rule !== String(step.rule));
    panel.querySelectorAll("[data-result]").forEach(row =>
      row.classList.toggle("selected",row.dataset.result === String(step.rule)));
    prompt.setAttribute("aria-describedby","film-progress " +
      (end ? "film-rule-" + step.rule : "film-file-" + step.letter));
    panel.querySelector("[data-film-vote]").hidden = end;
    back.disabled = clear.disabled = !next;
    const entries = [...next].map((v,i) => steps[next.slice(0,i)].letter + " " + (v === "Y" ? "yes" : "no"));
    log.textContent = entries.length ? "Your answers · " + entries.join(" · ") : "";
    log.hidden = !entries.length;
    path = next;
    if (move) {
      const url = new URL(location.href);
      if (next) url.searchParams.set("answers",next);
      else url.searchParams.delete("answers");
      try {history.replaceState(null,"",url);} catch {}
      prompt.focus({preventScroll:true});
      const bounds = prompt.getBoundingClientRect();
      if (bounds.top < 85 || bounds.bottom > innerHeight - 80) {
        prompt.scrollIntoView({block:"start"});
      }
    }
  }

  panel.querySelectorAll("[data-reply]").forEach(item => {
    item.addEventListener("click",() => {
      const next = path + item.dataset.reply;
      if (Object.hasOwn(steps,next)) display(next,true);
    });
  });
  back.addEventListener("click",() => display(path.slice(0,-1),true));
  clear.addEventListener("click",() => display("",true));
  display(path,false);
  panel.querySelector(".film-files").open = false;
  interview.hidden = false;
})();
