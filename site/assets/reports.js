(() => {
  const root=document.querySelector("#eight-conflicts");
  if(!root) return;
  const score=root.querySelector(".pair-score");
  const groups=Array.from(root.querySelectorAll(".report-pair"),group=>({
    rows:Array.from(group.querySelectorAll(".pair-line")),
    label:group.querySelector("summary b"),
    note:group.querySelector(".pair-result"),
  }));
  function update(){
    let conflicts=0;
    for(const {rows,label,note} of groups){
      const answers=new Set(rows.filter(row=>!row.querySelector(":checked")).map(row=>row.dataset.value));
      const clash=answers.size>1;
      label.textContent=clash?"Conflict":"One answer";
      label.classList.toggle("pair-differs",clash);
      note.textContent=clash?"Two answers remain. Try leaving out the other entry.":
        "The index now gives "+Array.from(answers)[0]+".";
      if(clash) conflicts++;
    }
    score.textContent=conflicts===0?"All eight groups give one answer.":
      conflicts===1?"One group still has two answers.":conflicts+" groups still have two answers.";
  }
  root.querySelector("[data-solve]").addEventListener("click",()=>{
    for(const {rows} of groups){
      const choice=rows.find(row=>!row.querySelector(":checked")&&
        rows.slice(2).some(other=>other.dataset.value!==row.dataset.value));
      if(choice) choice.querySelector("input").checked=true;
    }
    update();
  });
  root.querySelector("[data-reset]").addEventListener("click",()=>{
    for(const {rows} of groups) rows[0].querySelector("input").checked=true;
    update();
  });
  update();
  root.querySelectorAll("[hidden]").forEach(el=>el.hidden=false);
  root.addEventListener("change",update);
  window.addEventListener("pageshow",update);
})();
