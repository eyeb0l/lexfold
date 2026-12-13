(() => {
  const root=document.querySelector("#try-the-four-notes");
  if(!root) return;
  const cases=root.dataset.cases.split(" ");
  const choices=Array.from(root.querySelectorAll("[data-show]"));
  const inputs=Array.from(root.querySelectorAll("input"));
  const lines=root.querySelectorAll(".van-strings g");
  const tally=root.querySelectorAll(".van-survive i");
  const [name,outcome,remaining]=root.querySelector(".van-total").children;
  let current=cases.indexOf(root.dataset.observed);
  function draw() {
    const code=cases[current];
    const passes=(pair,i)=>!inputs[i].checked || pair[i]===inputs[i].value;
    const checked=inputs.filter(box=>box.checked);
    let differences=0, count=0;
    inputs.forEach((box,i)=>{
      const y=50+100*i, end=50+100*cases[0].indexOf(code[i]);
      const d="M0 "+y+" C45 "+y+" 55 "+end+" 100 "+end;
      const g=lines[i];
      g.querySelectorAll("path").forEach(path=>path.setAttribute("d",d));
      for(const key of ["y1","y2"]) g.querySelector("line").setAttribute(key,end);
      g.classList.toggle("different",y!==end);
      const pair=document.getElementById(box.getAttribute("aria-describedby"));
      pair.querySelector(".sr").textContent="Both addresses point to ("+code[i]+").";
      pair.querySelector("small").textContent=!box.checked?"Unchecked":y===end?"Matches":"Different";
      pair.classList.toggle("caught",!passes(code,i));
      if(!passes(code,i)) differences++;
    });
    cases.forEach((pair,i)=>{
      const included=inputs.every((box,j)=>passes(pair,j));
      tally[i].classList.toggle("passes",included);
      tally[i].classList.toggle("current",i===current);
      if(included) count++;
    });
    choices.forEach(button=>button.setAttribute("aria-pressed",String(code===button.dataset.show)));
    name.textContent="Arrangement "+(current+1)+" of 24"+
      (code===root.dataset.observed?" · Links on the page":current===0?" · Printed references":"");
    outcome.textContent=!checked.length?"No checks selected.":
      differences===0?"All selected notes match.":
      differences===1?"One selected note differs.":differences+" selected notes differ.";
    remaining.textContent=count===1?"Only one arrangement passes.":
      count===24?"Every arrangement passes.":count+" of the 24 arrangements pass.";
  }
  root.addEventListener("change",draw);
  choices.forEach(button=>button.addEventListener("click",()=>{
    current=cases.indexOf(button.dataset.show);
    draw();
  }));
  root.querySelector("[data-next]").addEventListener("click",()=>{
    current=(current+1)%cases.length;
    draw();
  });
  draw();
  root.querySelectorAll("[hidden]").forEach(item=>item.hidden=false);
  window.addEventListener("pageshow",draw);
})();
