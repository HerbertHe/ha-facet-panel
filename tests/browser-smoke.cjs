/* Synthetic browser test, never connects to a real HA server. */
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch({headless:true, executablePath: process.env.CHROME_PATH || undefined});
  try {
    const page = await browser.newPage({viewport:{width:1440,height:960}});
    const errors=[];page.on("pageerror",e=>errors.push(e.message));
    await page.goto(process.env.FACET_PREVIEW_URL || "http://127.0.0.1:18765/tests/preview.html");
    await page.getByText("FACET panel · Example",{exact:true}).waitFor({state:"attached"});
    await page.locator("facet-manager-panel .group > summary").filter({hasText:"Living room"}).waitFor();
    await page.getByRole("button",{name:"Preview",exact:true}).click();
    await page.waitForFunction(()=>window.demoCalls.some(m=>m.type==="facet_panel/preview"));
    await page.screenshot({path:process.env.FACET_SCREENSHOT||"docs/manager-desktop.png",fullPage:false});
    await page.getByRole("button",{name:"Weather & voice",exact:true}).click();
    await page.locator("facet-manager-panel .context-grid").waitFor();
    await page.getByPlaceholder("Task complete…").fill("Synthetic task complete");
    await page.getByRole("button",{name:"Send",exact:true}).click();
    await page.getByText("Notice sent to the panel.",{exact:true}).waitFor();
    assert.equal(await page.evaluate(()=>window.demoCalls.find(m=>m.type==="facet_panel/notice").message),"Synthetic task complete");
    await page.setViewportSize({width:390,height:844});
    await page.getByRole("button",{name:"Rooms & devices",exact:true}).click();
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true);
    await page.getByRole("button",{name:"Save & sync",exact:true}).click();
    await page.getByText("Saved; catalog sync queued.",{exact:true}).waitFor();
    assert.deepEqual(errors,[]);
    // Chinese localization and native selector layout: actual frontend, fictional HA data.
    const previewUrl=new URL(process.env.FACET_PREVIEW_URL || "http://127.0.0.1:18765/tests/preview.html");
    previewUrl.searchParams.set("lang","zh");
    await page.setViewportSize({width:1280,height:900});
    await page.goto(previewUrl.href);
    await page.getByRole("heading",{name:"智控面板",exact:true}).first().waitFor();
    await page.locator("facet-manager-panel #facet-panel-select").waitFor();
    const selectorLayout=await page.evaluate(()=>{
      const root=document.querySelector("facet-manager-panel").shadowRoot;
      const select=root.querySelector("#facet-panel-select");
      const rect=select.getBoundingClientRect(), sibling=root.querySelector(".summary-body").getBoundingClientRect();
      return {height:rect.height,y:rect.y,siblingY:sibling.y,appearance:getComputedStyle(select).appearance,caret:root.querySelector(".select-caret").getBoundingClientRect().width,emptyStatus:getComputedStyle(root.querySelector(".info-line")).display};
    });
    assert.equal(selectorLayout.height,44);
    assert(Math.abs(selectorLayout.y-selectorLayout.siblingY)<1);
    assert.equal(selectorLayout.appearance,"none");
    assert(selectorLayout.caret>0);
    assert.equal(selectorLayout.emptyStatus,"none");
    await page.locator("facet-manager-panel #facet-panel-select").selectOption("fixture-panel-2");
    await page.waitForFunction(()=>window.demoCalls.some(x=>x.type==="facet_panel/describe"&&x.panel==="fixture-panel-2"));
    await page.locator("facet-manager-panel #facet-panel-select").selectOption("fixture-panel-1");
    await page.waitForFunction(()=>document.querySelector("facet-manager-panel").shadowRoot.querySelector("#facet-panel-select").value==="fixture-panel-1");
    if(process.env.FACET_SCREENSHOT_ZH)await page.screenshot({path:process.env.FACET_SCREENSHOT_ZH,fullPage:false});
    await page.setViewportSize({width:390,height:844});
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true);
    await page.getByRole("button",{name:"天气与通知",exact:true}).click();
    await page.locator("facet-manager-panel .context-grid").waitFor();
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true);
    if(process.env.FACET_SCREENSHOT_MOBILE)await page.screenshot({path:process.env.FACET_SCREENSHOT_MOBILE,fullPage:false});
    previewUrl.searchParams.set("dark","1");
    await page.goto(previewUrl.href);
    await page.locator("facet-manager-panel #facet-panel-select").waitFor();
    assert.equal(await page.locator("facet-manager-panel").getAttribute("data-dark"),"");
    assert.equal(await page.evaluate(()=>getComputedStyle(document.querySelector("facet-manager-panel").shadowRoot.querySelector("#facet-panel-select")).colorScheme),"dark");
    assert.deepEqual(errors,[]);
    console.log("PASS: English and Chinese desktop/mobile, aligned 44px select, custom caret, panel selection, dark native menu scheme, no overflow, notice/save and no JS errors");
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
