(() => {
  const root=document.getElementById("compare-five");
  if(!root) return;
  const messages={
    original:"All five passages retain the January wording.",
    trial:"These are trial substitutions. Two would change the tax rule after the instruction had been repealed.",
    checked:"Keep the two tax references. Add the exemption in two places for a new case outside the savings. One question stays open.",
  };
  function update(){
    const view=root.querySelector(":checked").value;
    root.querySelector('[role="status"]').textContent=messages[view];
    for(const trial of root.querySelectorAll(".notice-trial")){
      const checked=view==="checked", action=trial.dataset.action;
      const revised=view==="trial"||checked&&action==="change";
      const uncertain=checked&&action==="open";
      for(const word of trial.querySelectorAll("[data-words]")){
        word.hidden=word.dataset.words!==(revised?"new":"old");
      }
      for(const join of trial.querySelectorAll(".instead")) join.hidden=!uncertain;
      trial.querySelector(".notice-verdict").hidden=!checked;
    }
  }
  root.querySelector("fieldset").hidden=false;
  root.querySelector('[role="status"]').hidden=false;
  update();
  root.addEventListener("change",update);
  window.addEventListener("pageshow",update);
})();
