// Run from repository root with playwright-core and a local Chromium executable.
const {chromium}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const fs=require('node:fs'),assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 try{
  for(const width of [390,1280]){
   const page=await browser.newPage({viewport:{width,height:800}});
   page.setDefaultTimeout(8000);
   const errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.route('**/*',r=>{
    const u=new URL(r.request().url()),file=u.pathname.slice(1)||'index.html';
    if(u.host==='test.local'&&/^(index.html|photos\/[\w-]+\.json)$/.test(file)&&fs.existsSync(file))return r.fulfill({path:file});
    if(r.request().resourceType()==='image')return r.fulfill({contentType:'image/svg+xml',body:'<svg xmlns="http://www.w3.org/2000/svg" width="280" height="180"><rect width="100%" height="100%" fill="#678"/></svg>'});
    return r.fulfill({status:404,body:''});
   });
   await page.goto('https://test.local/',{waitUntil:'domcontentloaded'});
   await page.waitForFunction(()=>!!document.getElementById('photoManage255')?.onclick);
   await page.locator('#photoManage255').click();
   const m=page.locator('#photoManager'),filter=m.locator('select'),zoom=page.locator('.photoZoom');
   const names=await filter.locator('option').allTextContents();
   console.log(width,names);
   assert.ok(!names.some(n=>/全候補|追加候補/.test(n)));
   const total=JSON.parse(fs.readFileSync('photos/manifest.json','utf8')).photos.length;
   assert.ok(names.includes('採用中（'+total+'）'));assert.ok(names.includes('保留中（0）'));assert.ok(names.includes('自動判定の除外候補（0）'));
   await filter.selectOption('active');
   const cards=m.locator('.pm-card img'),first=await cards.nth(0).getAttribute('src');
   const second=await cards.nth(1).getAttribute('src'),third=await cards.nth(2).getAttribute('src');
   await cards.first().click();
   const buttons=zoom.locator('.zoom-tools button');
   await buttons.nth(0).click();
   assert.equal(await zoom.locator('img').getAttribute('src'),second);
   await buttons.nth(1).click();
   assert.equal(await zoom.locator('img').getAttribute('src'),third);
   await zoom.locator('img').click();await zoom.waitFor({state:'detached'});
   const state=await page.evaluate(()=>[JSON.parse(localStorage.liveLogPhotoPreferred257),JSON.parse(localStorage.liveLogPhotoExcluded255)]);
   assert.ok(state[0].includes(first)&&state[1].includes(second));
   const remaining=()=>cards.evaluateAll(imgs=>imgs.map(img=>img.getAttribute('src')));
   const after=await remaining();
   assert.ok(after.includes(first)&&!after.includes(second)&&after.includes(third));
   await m.locator('[data-p=undo]').click();
   assert.ok((await remaining()).includes(second));
   await filter.selectOption('active');
   await cards.last().click();
   await buttons.nth(2).click();
   await zoom.locator('img').waitFor({state:'visible'});
   await page.mouse.click(1,1);await zoom.waitFor({state:'detached'});
   assert.ok(await m.isVisible());
   assert.deepEqual(errors,[]);
   await page.close();
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
