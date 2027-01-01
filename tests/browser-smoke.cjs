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
    console.log("PASS: desktop preview, tab navigation, synthetic notice, mobile layout, save/sync, no JS errors");
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
