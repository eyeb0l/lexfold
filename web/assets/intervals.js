(() => {
  const root=document.getElementById("keep-the-warning");
  if(!root) return;
  const choices=Array.from(root.querySelectorAll("input"));
  const groups=Array.from(root.querySelectorAll(".copy-pattern"));
  const total=Number(root.dataset.total);
  const [number,note]=root.querySelector('[role="status"]').children;
  function update(){
    let count=0;
    for(const group of groups){
      const warnings=choices.filter((_,i)=>group.dataset.flags[i]==="1");
      const kept=warnings.some(box=>box.checked);
      if(kept) count+=Number(group.dataset.count);
      group.classList.toggle("lost",!kept);
      group.querySelector("summary b").textContent=kept?"Kept":"Lost";
      group.querySelectorAll("dt small").forEach((label,i)=>{
        label.textContent=warnings[i].checked?"Copied":"Left out";
      });
    }
    number.textContent=count+" of "+total+" pages";
    note.textContent=count===total?"Every copy carries a warning.":
      (total-count)+" "+(total-count===1?"copy loses":"copies lose")+" every warning.";
    root.querySelector(".copy-track span").style.width=100*count/total+"%";
  }
  update();
  root.querySelectorAll("[hidden]").forEach(el=>el.hidden=false);
  root.addEventListener("change",update);
  window.addEventListener("pageshow",update);
})();
