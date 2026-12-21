const {chromium}=require('playwright');
const {strict:assert}=require('node:assert');
const path=require('node:path');
(async()=>{
 const browser=await chromium.launch({executablePath:'/opt/google/chrome/chrome',headless:true,args:['--no-sandbox']});
 const page=await browser.newPage({viewport:{width:1310,height:820}});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('file://'+path.resolve('outputs/rocket-state-graph.html'));
 const stats=()=>page.locator('#facts dd').allTextContents();
 const click=id=>page.locator('#'+id).click();
 await page.waitForTimeout(700);
 assert.equal(await page.locator('#progress').textContent(),'Event 2 / 16');
 await page.screenshot({path:path.resolve('work/rocket-graph-desktop.png')});
 for(const [i,expected] of [[0,12],[1,5],[2,0],[3,null]]){
   await page.selectOption('#dataset',String(i));
   const summary=await page.evaluate(()=>{
     while(!el('step').disabled)el('step').click();
     return {n:events.length,misses:selected.misses};
   });
   if(expected!==null)assert.equal(summary.misses,expected);
   console.log('demo',i,summary);
 }
 await page.selectOption('#dataset','0');await click('reset');await click('skip');
 assert.match(await page.locator('#route').textContent(),/Hypothetical/);await click('back');
 await click('play');await page.waitForTimeout(1000);await click('play');
 assert.equal(await page.locator('#progress').textContent(),'Event 2 / 16');
 async function upload(data){await page.locator('#file').setInputFiles({name:'test.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(data))});}
 await upload({events:[{pc:'0x404',taken:'T'}]});await page.waitForFunction(()=>el('error').textContent.includes('outcome'));
 assert.equal(await page.locator('#progress').textContent(),'Event 2 / 16');
 await upload({events:Array.from({length:12},()=>({pc:'0x0',taken:false}))});
 await page.waitForFunction(()=>el('progress').textContent==='Event 0 / 12');
 const merged=await page.evaluate(()=>{
   const root=selected;
   let a=root,b=root;
   for(let i=0;i<12;i++){a=expand(a,false);b=expand(b,i===0);}
   return {same:a.node===b.node,real:a.observed,hyp:b.observed,a:a.misses,b:b.misses};
 });
 assert.equal(merged.same,true);assert.equal(merged.real,true);assert.equal(merged.hyp,false);assert.notEqual(merged.a,merged.b);
 await page.selectOption('#dataset','2');await click('step');
 assert((await stats()).includes('0x8000000C · different'));
 await page.emulateMedia({reducedMotion:'reduce'});await page.setViewportSize({width:375,height:830});
 await page.waitForTimeout(200);assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await click('step');await page.locator('.node.active').click();
 await page.screenshot({path:path.resolve('work/rocket-graph-mobile.png')});
 assert.equal(await page.locator('.node.active').evaluate(n=>getComputedStyle(n).animationName),'none');
 assert.equal(errors.length,0,errors.join('; '));
 console.log('Verified import, path navigation, animation preference, replay, full-state merge and mobile layout');
 await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
