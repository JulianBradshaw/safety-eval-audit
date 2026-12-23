// Optional local browser QA. Requires Playwright and Chromium.
// node tests/demo.cjs from a checkout. Set EDGE to a browser executable to
// override Chromium, PW_MODULE for a custom Playwright location, and CAPTURES
// to an existing directory for screenshots. No account or network is needed.
const fs=require("fs"),path=require("path"),assert=require("assert/strict");
const {pathToFileURL}=require("url");
const {chromium}=require(process.env.PW_MODULE||"playwright");
const doc=path.resolve(process.env.DOCS||path.join(__dirname,"../docs"));
const expected=process.env.EXPECTED||0;

const out=process.env.CAPTURES||"";
const view=pathToFileURL(path.join(doc,"index.html")).href;
(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.EDGE?{executablePath:process.env.EDGE}:{})});
 try{
  const page=await browser.newPage({viewport:{width:1380,height:960},colorScheme:"light"});
  page.setDefaultTimeout(4200);
  const errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  page.on("request",r=>{if(!r.url().startsWith("file:"))errors.push("Remote resource")});
  const click=id=>page.locator("#"+id).click();
  const shot=async name=>{if(out)await page.screenshot({path:path.join(out,name+".png"),fullPage:true})};
  const noOverflow=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),"horizontal overflow "+page.url());
  await page.goto(view+"#case=1");
  await page.waitForSelector("#app");
  assert.equal(await page.locator("#result").textContent(),"");
  const count=await page.evaluate(()=>window.AUDIT_DATA.cases.length);
  const ids=await page.evaluate(()=>window.AUDIT_DATA.cases.map(c=>c.id));
  assert.equal(new Set(ids).size,count);
  assert(count>=2);
  if(+expected)assert.equal(count,+expected);
  await shot("human");
  await noOverflow();
  await click("rules");
  assert((await page.locator("#body").innerText()).length>200);
  await page.keyboard.press("Escape");
  await click("about");
  await click("close");
  await click("settings");
  assert.equal(await page.locator("#caseList button").count(),count);
  await page.locator("select").first().selectOption({index:1});
  assert(await page.locator("#caseList button").count()<count);
  await page.locator("select").first().selectOption({index:0});
  await page.locator("#caseList button").nth(1).click();
  await page.waitForURL("**#case=2");
  await page.waitForFunction(()=>document.querySelector("#number").textContent.endsWith("02"));
  await click("agent");
  const lang=await page.evaluate(()=>window.AUDIT_DATA.cases[1]);
  await page.fill("#find","does-not-exist-555123");
  assert.equal(await page.locator("#paths button").count(),0);
  const needle=lang.files[0].text.match(/[a-zA-Z]{3,}/)[0];
  await page.fill("#find",needle);
  assert(await page.locator("#content mark.active").count()>0);
  await click("nextHit");
  await page.fill("#find","");
  assert.equal(await page.locator("#paths button").count(),lang.files.length);
  await page.locator("#paths button").last().click();
  assert.equal(await page.locator("#content").textContent(),lang.files.at(-1).text);
  await shot("agent");
  const [file]=await Promise.all([page.waitForEvent("download"),click("download")]);
  const payload=fs.readFileSync(await file.path(),"utf8");
  assert(payload.startsWith("SAFETY NOTICE")&&payload.indexOf("untrusted data")<payload.indexOf("UNTRUSTED EVIDENCE PACKET"));
  assert(!payload.includes("DECLARATION SUMMARY")&&payload.endsWith(JSON.stringify(lang.files,null,2))&&!payload.includes(lang.rationale));
  await page.evaluate(()=>Object.defineProperty(navigator,"clipboard",{value:undefined,configurable:true}));
  await click("copy");
  assert.equal(await page.locator("textarea").inputValue(),payload);
  await click("close");
  await click("back");
  assert(await page.locator("#submit").isDisabled());
  await page.locator("input[name=verdict][value="+lang.verdict+"]").check();
  await click("submit");
  await page.reload();
  assert(await page.locator("#result").isVisible());
  assert((await page.locator("#result").innerText()).includes(lang.rationale));
  await shot("result");
  await click("shuffle");
  await page.waitForFunction(()=>location.hash!=="#case=2");
  await page.setViewportSize({width:375,height:812});
  await shot("phone");
  await noOverflow();
  await click("settings");
  await shot("settings");
  page.once("dialog",d=>d.accept());
  await page.locator(".reset").click();
  assert((await page.locator("#done").innerText()).startsWith("0 /"));
  await click("settings");
  const pickGroup=await page.evaluate(()=>window.AUDIT_DATA.cases.some(c=>c.collection==="Follow-ups")?"Follow-ups":window.AUDIT_DATA.cases[0].collection);
  await page.locator("select").first().selectOption(pickGroup);
  await page.locator(".settings-summary button").click();
  await page.waitForFunction(name=>document.querySelector("#collection").textContent===name,pickGroup);
  await noOverflow();
  await page.goto(view+"?collection="+encodeURIComponent(pickGroup));
  await page.waitForFunction(name=>document.querySelector("#collection").textContent===name,pickGroup);
  await noOverflow();
  await click("agent");
  await noOverflow();
  await shot("phone-files");
  await click("human");
  const largest=await page.evaluate(()=>window.AUDIT_DATA.cases.map((c,i)=>({n:i+1,size:JSON.stringify(c.files).length})).sort((a,b)=>b.size-a.size)[0].n);
  await page.evaluate(n=>location.hash="case="+n,largest);
  await page.waitForFunction(n=>document.querySelector("#number").textContent==="Case "+String(n).padStart(2,"0"),largest);
  await noOverflow();
  await shot("large-mobile");
  await page.setViewportSize({width:1350,height:960});
  await shot("large-desktop");
  await click("agent");
  const large=await page.evaluate(n=>window.AUDIT_DATA.cases[n-1],largest);
  const maxFile=large.files.reduce((a,b)=>a.text.length>b.text.length?a:b);
  await page.locator("#paths button").nth(large.files.findIndex(f=>f.path===maxFile.path)).click();
  assert.equal(await page.locator("#content").textContent(),maxFile.text);
  await noOverflow();
  await shot("large-files");
  await click("back");
  await page.emulateMedia({colorScheme:"dark"});
  await shot("dark");
  await page.setViewportSize({width:330,height:760});
  for(let i=0;i<count;i++){
    await page.evaluate(i=>location.hash="case="+(i+1),i);
    await page.waitForFunction(i=>document.querySelector("#number").textContent==="Case "+String(i+1).padStart(2,"0"),i);
    await noOverflow();
    const current=await page.evaluate(i=>window.AUDIT_DATA.cases[i],i);
    assert(current.files.length&&current.evidence.length&&current.rationale);
    assert(!await page.locator("#result").isVisible());
    if(i===0){
      const ref=page.locator("#evidence button").first();
      await ref.click();
      if (await page.locator("#modal").isVisible()) await page.locator("#modal .fileref").first().click();
      assert(await page.locator("#files").isVisible());
      await click("back");
    }
    const refs=new Set(current.files.map(f=>f.path));
    for(const r of [...current.evidence.flatMap(e=>e.refs||[]),...(current.decisive||[])])assert(refs.has(r),r);
    await click("agent");
    await noOverflow();
    await click("human");
    await page.locator("input[name=verdict]").nth(i%3).check();
    await click("submit");await noOverflow();
    if(current.comparison?.full){
      await page.locator("#result summary").click();
      assert(await page.locator("#result .history").isVisible());
      if(current.id==="later-F14") {
        const history=await page.locator("#result .history").innerText();
        assert(history.includes("Missed corrections") && history.includes("Unsupported (grader uncertain)"));
      }
      assert((await page.locator("#result .history").innerText()).includes("Opus 5.5"));
      const panel=await page.locator("#result .history").innerText();
      assert.equal(panel.match(/Helium High · /g)?.length,1);
      assert.equal(panel.match(/Sonnet 4\.6 · /g)?.length,1);
      const recovered=["main-B4","later-F09","later-F12","later-F25","later-F33"].includes(current.id);
      assert.equal(panel.includes("Sonnet 4.6 retry"),recovered);
      assert.equal(panel.includes("Sonnet 4.6 · Incomplete"),recovered);
      if(current.id==="revision-P3")assert(panel.includes("Unsupported (grader uncertain)"));
      if(panel.includes("Source withheld"))assert(!panel.split("Source withheld")[1].includes("Sonnet 4.6"));
      assert.equal(panel.includes("Helium High retry"),current.id==="revision-R2");
      if(current.id==="revision-R2")assert(panel.includes("Timed out") && panel.includes("Excluded from first attempts"));
      if(panel.includes("Source withheld"))assert(!panel.split("Source withheld")[1].includes("Helium High"));
      await noOverflow();
    }else assert((await page.locator("#result").innerText()).includes("Practice variant"));
  }
  assert.equal(await page.locator("#done").innerText(),count+" / "+count+" reviewed");
  await page.goto(view+"#case=later-F14");
  await page.waitForFunction(()=>document.querySelector("#number").textContent==="Case 49");
  assert.deepEqual(errors,[]);
  console.log("Passed browser checks for",count,"cases, including mobile layout and local-only export.");
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
