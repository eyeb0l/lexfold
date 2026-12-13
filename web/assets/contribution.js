(() => {
  const root = document.getElementById("try-the-dates");
  if (!root) return;
  const controls = root.querySelector(".contribution-controls");
  const active = name => controls.querySelector('input[name="' + name + '"]:checked').value;
  const day = n => n === 3 ? "Monday" : n === 7 ? "Friday" : "No date";
  const story = root.querySelector("[data-story]");
  const note = root.querySelector("[data-question]");
  const status = root.querySelector('[role="status"]');
  const reset = root.querySelector("[data-reset]");

  function write(row, date, reason) {
    const result = root.querySelector('[data-day="' + row + '"]');
    result.textContent = day(date);
    result.classList.toggle("undated", date === null);
    root.querySelector('[data-reason="' + row + '"]').textContent = reason;
  }

  function apply(announce = true) {
    const agreement = Number(active("agreement")) || null;
    const payment = Number(active("payment")) || null;
    const admits = active("admission") === "yes";
    const earlier = admits ? agreement : null;
    const after = agreement !== null && payment !== null && agreement > payment;
    const judicial = agreement === null || after ? payment : agreement;
    const words = admits ? "The firm admits liability. " : "The firm reserves its position on liability. ";
    let facts, explanation, takeaway;
    if (after) {
      facts = "Payment is on Monday. The only recorded agreement is on Friday.";
      explanation = "On these inputs, payment comes first.";
      takeaway = "Test the facts before using this result. After full payment, what amount is still to be paid? A note on Friday may simply record an agreement made earlier.";
    } else if (agreement === null && payment === null) {
      facts = "The parties have neither fixed an amount nor made a payment.";
      explanation = "Neither event has occurred.";
      takeaway = "An offer alone would leave all three rows unchanged.";
    } else if (agreement === null) {
      facts = "It pays on " + day(payment) + " without agreeing an amount first.";
      explanation = "The payment itself supplies the missing date.";
      takeaway = "The later words already cover payment. Look at what the Court has to supply to make the date work.";
    } else if (payment === null) {
      facts = "The parties fix the amount on " + day(agreement) + ". The firm has yet to pay.";
      explanation = "The agreement is enough even though the payment is still to come.";
      takeaway = "Waiting to see a payment would miss a date that is already available.";
    } else if (payment === agreement) {
      facts = "It agrees the sum and pays it on " + day(payment) + ".";
      explanation = "Agreement and payment fall on the same day.";
      takeaway = "Here either event gives the same date. You can see the difference by removing the agreement.";
    } else {
      facts = "It agrees the amount on Monday and pays on Friday.";
      explanation = "The parties fix the amount four days before payment.";
      takeaway = "Looking only for the payment would start the clock four days late.";
    }
    story.textContent = words + facts;
    write("earlier", earlier, !admits
      ? "There is no admission. This limb gives no answer on its own."
      : agreement === null ? "Admission alone supplies no agreed amount."
      : "The firm admits liability and agrees a sum in discharge.");
    write("later", agreement, agreement === null
      ? "There is no agreement from which to read a date."
      : "The parties agree the amount. Admission makes no difference.");
    write("judicial", judicial, explanation);
    note.textContent = takeaway;
    if (announce) status.textContent = "1963, " + day(earlier) + ". 1980, " + day(agreement)
      + ". Court, " + day(judicial) + ". " + explanation + " " + takeaway;
  }
  controls.addEventListener("change", () => apply());
  reset.addEventListener("click", () => {
    for (const input of controls.querySelectorAll("input")) input.checked = input.defaultChecked;
    apply();
  });
  apply(false);
  controls.hidden = reset.hidden = false;
})();
