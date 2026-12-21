const {chromium}=require('playwright');
const path=require('node:path'),fs=require('node:fs');
(async()=>{
 const browser=await chromium.launch({executablePath:'/opt/google/chrome/chrome',args:['--no-sandbox']});
 const ctx=await browser.newContext({viewport:{width:1100,height:710},recordVideo:{dir:path.resolve('work/graph-video'),size:{width:1100,height:710}}});
 const page=await ctx.newPage();await page.goto('file://'+path.resolve('outputs/rocket-state-graph.html'));
 await page.waitForTimeout(750);await page.click('#step');await page.waitForTimeout(850);await page.click('#step');await page.waitForTimeout(850);
 await page.click('#skip');await page.waitForTimeout(900);await page.click('#step');await page.waitForTimeout(900);await page.click('#step');await page.waitForTimeout(1000);
 await ctx.close();fs.writeFileSync('work/graph-video-path.txt',await page.video().path());await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
