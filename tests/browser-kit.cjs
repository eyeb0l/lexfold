"use strict";
const fs = require("node:fs");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const playwright = require("playwright");
const assert = require("node:assert/strict");
const root = path.resolve(__dirname,"..");
const site = path.join(root,"site");
const directory = fs.readdirSync(site).filter(f => f.endsWith(".html")).sort().map(name => name.slice(0,-5));
const selected = process.env.LEXFOLD_PAGES?.split(",") || directory;

function address(name) {
  const [,file,extra] = /^([^?#]+)(.*)$/.exec(name);
  return pathToFileURL(path.join(site,file+".html")).href+extra;
}

async function launch(engine) {
  if (engine === "chrome") return playwright.chromium.launch({channel:"chrome"});
  if (!["chromium","webkit","firefox"].includes(engine)) throw Error("Unknown engine "+engine);
  return playwright[engine].launch();
}

async function reader(browser,errors,options={}) {
  const context=await browser.newContext({offline:true, locale:"en-GB", timezoneId:"Europe/London",
    reducedMotion:"reduce",viewport:{width:1280,height:900},...options});
  const page=await context.newPage();
  page.setDefaultTimeout(12000);
  const place=()=>page.url().split("/").at(-1);
  page.on("request",r=>{
    if(!/^(?:file|data|blob):/.test(r.url())) errors.push([place(),"external request",r.url()]);
  });
  page.on("pageerror",err=>errors.push([place(),"script",err.message]));
  page.on("requestfailed",req=>errors.push([place(),"missing",req.url().split("/").at(-1),req.failure()?.errorText]));
  return page;
}

async function fontsReady(page) {
  // Firefox with scripting disabled can leave page promises unresolved.
  // Force layout first, then inspect the synchronous font API from outside.
  const deadline=Date.now()+10000;
  do {
    if(await page.evaluate(()=>{
      document.documentElement.getBoundingClientRect();
      return document.fonts.status==="loaded";
    })) return;
    await new Promise(resolve=>setTimeout(resolve,25));
  } while(Date.now()<deadline);
  throw Error("Timed out waiting for local fonts");
}

async function visit(page,name) {
  await page.goto(address(name),{waitUntil:"load",timeout:35000});
  await fontsReady(page);
}

function report(result) {
  const data = JSON.stringify(result,null,2)+"\n";
  if(process.env.LEXFOLD_OUTPUT) fs.writeFileSync(process.env.LEXFOLD_OUTPUT,data);
  else process.stdout.write(data);
  if(result.errors?.length) {
    console.error(result.errors.length+" errors",JSON.stringify(result.errors.slice(0,5)).slice(0,1400));
    process.exitCode=1;
  }
}

module.exports={fs,path,root,site,directory,selected,launch,reader,visit,address,fontsReady,assert,report};
