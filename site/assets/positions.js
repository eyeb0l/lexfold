(() => {
  "use strict";
  const root = document.getElementById("lookup");
  const lists = JSON.parse(root.dataset.lists);
  const course = root.querySelector('[name="list"]');
  const label = root.querySelector('[name="label"]');
  const params = new URLSearchParams(location.search);

  function show(column, row) {
    const panel = root.querySelector('[data-by="' + column + '"]');
    panel.querySelector("strong").textContent = row ? "(" + row.label + ") · Item " + row.position : "No position";
    panel.querySelector("p").textContent = row ? row.opening : "This label is not an ordinary Roman numeral.";
  }

  function compare() {
    const rows = lists[course.selectedIndex].rows;
    const wanted = rows[label.selectedIndex];
    const counted = wanted.count === null ? undefined : rows[wanted.count - 1];
    root.querySelector("[data-lookup-summary]").textContent = !counted
      ? "Only a label search can find this item."
      : wanted === counted ? "Both methods find the same item."
      : "Counting takes you " + (wanted.position - counted.position === 1 ? "one place" : "two places") + " too early.";
    show("label", wanted);
    show("position", counted);
  }

  function pick(preferred) {
    const list = lists[course.selectedIndex];
    label.replaceChildren(...list.rows.map(row => new Option("(" + row.label + ")", row.label)));
    label.value = list.rows.some(row => row.label === preferred) ? preferred : list.default;
    root.querySelector("[data-original]").href = list.url;
    compare();
  }

  const initial = lists.find(row => row.id === params.get("list"));
  if (initial) course.value = initial.id;
  course.addEventListener("change", () => pick());
  label.addEventListener("change", compare);
  pick(params.get("label"));
  root.hidden = false;
})();
