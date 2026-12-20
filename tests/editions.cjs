/* Run through editions.py, which extracts only the public reading copies. */
"use strict";
const {pathToFileURL}=require("node:url");
const {fs,path,launch,reader,fontsReady,report,assert}=require("./browser-kit.cjs");
const [base,engine]=process.argv.slice(2);
const axe=process.argv.includes("--axe")?require("./accessible.cjs"):null;
const paper=process.argv.includes("--print");

async function run(){
  const browser=await launch(engine);
  const errors=[], sizes=[16,24,32];
  const data={engine,version:browser.version(),sizes,book:0,masters:0,sheets:0,views:0,
    axe:axe?.version,manual:[],errors};
  try{
    const page=await reader(browser,errors,{viewport:{width:320,height:800}});
    const names=fs.readdirSync(base,{recursive:true}).filter(n=>/\.x?html$/.test(n)).sort();
    for(const name of names){
      const file=path.join(base,name);
      const book=name.endsWith(".xhtml");
      await page.goto(pathToFileURL(file).href);
      await fontsReady(page);
      if(book)data.book++;
      else data.masters++;
      if(!await page.evaluate(()=>document.styleSheets.length && !document.querySelector("parsererror")))
        errors.push([name,"unparsed or unstyled"]);
      for(const size of sizes){
        const width=await page.evaluate(px=>{
          const root=document.documentElement;
          root.style.fontSize=px+"px";
          return root.scrollWidth-root.clientWidth;
        },size);
        if(width>1)errors.push([name,size,"overflow",width]);
        data.views++;
      }
      await page.evaluate(()=>document.documentElement.style.removeProperty("font-size"));
      if(axe){
        const {issues,manual,retested}=await axe.inspect(page);
        if(issues.length)errors.push([name,"axe",issues]);
        if(manual.length)data.manual.push([name,manual]);
        if(retested)(data.retestedInView||=[]).push([name,retested]);
      }
      if(book)continue;
      if(/[/\\][ab][1-8]\.html$/.test(name)){
        const box=page.getByRole("textbox",{name:"Working and sources"});
        await box.fill("123");
        await box.press("ControlOrMeta+a");
        await box.press("Backspace");
        assert.equal(await box.textContent(),"");
        const option=page.getByRole("checkbox",{name:"Low"});
        await option.check();
        await option.uncheck();
        data.sheets++;
        // Print the untouched master. A contenteditable box may retain a
        // line break after its text has been removed.
        await page.reload();
      }
      if(paper)for(const format of ["A4","Letter"]){
        const target=path.join(base,format,name.replace(/\.html$/,".pdf"));
        fs.mkdirSync(path.dirname(target),{recursive:true});
        await page.pdf({path:target,format,printBackground:true});
      }
    }
    assert.equal(data.sheets,16);
    assert.equal(data.masters,30);
    report(data);
  }finally{await browser.close();}
}
run().catch(e=>{console.error(e);process.exitCode=1;});
