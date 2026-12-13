const {chromium}=require(process.env.PLAYWRIGHT_CORE||'playwright-core');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,args:['--lang=ja-JP']});
 try{
  for(const width of [1280,390]){
   const page=await browser.newPage({locale:'ja-JP',viewport:{width,height:800}});
   page.setDefaultTimeout(5000);
   const requests=[];
   await page.route('**/*',route=>{
    const req=route.request();
    if(req.resourceType()==='document')return route.fulfill({path:process.env.TEST_HTML||'index.html'});
    if(req.url().endsWith('/dispatches')){
     requests.push(req.postDataJSON().inputs);
     return route.fulfill({status:403,body:''});
    }
    return route.abort();
   });
   await page.goto('https://test.local/');
   const date=page.locator('#setoliDate'),artist=page.locator('#setoliArtist');
   assert.equal(await date.getAttribute('type'),'date');
   await artist.fill('BUMP');
   await page.keyboard.press('Tab');
   await page.keyboard.type('20241201');
   assert.equal(await date.inputValue(),'2024-12-01');
   await date.fill('');
   await artist.click();
   await date.click();
   await page.keyboard.type('20240229');
   assert.equal(await date.inputValue(),'2024-02-29');
   await page.evaluate(()=>sessionStorage.setItem('liveLogWorkflowToken269','offline'));
   await page.click('#setoliTransferBtn');
   await page.waitForFunction(()=>!document.getElementById('setoliTransferBtn').disabled);
   assert.deepEqual(requests.map(x=>[x.artist,x.date]),[['BUMP','2024-02-29']]);
   console.log(width,'Tab, center click and mock dispatch passed');
   await page.close();
  }
 }finally{await browser.close();}
})();
