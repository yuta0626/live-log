// Run from repository root with playwright-core and a local Chromium executable.
const {chromium}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const fs=require('node:fs'),assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 try{
  for(const width of [390,1280]){
   const page=await browser.newPage({viewport:{width,height:800}});
   page.setDefaultTimeout(8000);
   const errors=[],requests=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.route('**/*',r=>{
    const u=new URL(r.request().url()),file=u.pathname.slice(1)||'index.html';
    if(u.pathname.endsWith('/dispatches')){
     requests.push(r.request().postDataJSON().inputs);
     return r.fulfill({status:403,body:''});
    }
    if(u.host==='test.local'&&/^(index.html|photos\/[\w-]+\.json)$/.test(file)&&fs.existsSync(file))return r.fulfill({path:file});
    if(r.request().resourceType()==='image')return r.fulfill({contentType:'image/svg+xml',body:'<svg xmlns="http://www.w3.org/2000/svg" width="280" height="180"><rect width="100%" height="100%" fill="#678"/></svg>'});
    return r.fulfill({status:404,body:''});
   });
   await page.goto('https://test.local/',{waitUntil:'domcontentloaded'});
   const field=page.locator('#setoliDate'),picker=page.locator('#setoliPicker');
   await page.locator('#setoliArtist').fill('BUMP');
   await field.click();
   await page.keyboard.type('20241201');
   await field.press('Tab');
   assert.equal(await field.inputValue(),'2024-12-01');
   await field.fill('2023/2/29');
   await field.press('Enter');
   assert.equal(await picker.inputValue(),'');
   assert.ok(await page.locator('#setoliDateError').isVisible());
   await field.fill('２０２４年２月２９日');
   assert.equal(await picker.inputValue(),'2024-02-29');
   await picker.fill('2025-03-09');
   assert.equal(await field.inputValue(),'2025-03-09');
   assert.ok(await picker.evaluate(el=>{
    const r=el.getBoundingClientRect();
    return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===el&&r.right<=innerWidth;
   }));
   await page.evaluate(()=>sessionStorage.setItem('liveLogWorkflowToken269','offline-test'));
   await field.fill('2025-04-31');
   await field.press('Enter');
   assert.equal(requests.length,0);
   await field.fill('2014/4/6');
   await page.locator('#setoliTransferBtn').click();
   await page.waitForFunction(()=>!document.getElementById('setoliTransferBtn').disabled);
   assert.equal(requests.length,1);
   assert.equal(requests[0].date,'2014-04-06');
   assert.equal(requests[0].artist,'BUMP');
   await field.fill('20240229');
   await field.press('Enter');
   await page.waitForFunction(()=>!document.getElementById('setoliTransferBtn').disabled);
   assert.equal(requests[1].date,'2024-02-29');
   assert.deepEqual(errors,[]);
   console.log(width,'date input, picker and simulated dispatch passed');
   await page.close();
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
