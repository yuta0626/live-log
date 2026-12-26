// A disposable browser context with local public assets only.
const {chromium}=require('playwright-core'),assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH});
 try{
  for(const width of [1280,390]){
   const page=await browser.newPage({locale:'ja-JP',viewport:{width,height:800}});
   const errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   page.setDefaultTimeout(9000);
   await page.route('**/*',route=>{
    const {origin,pathname}=new URL(route.request().url());
    if(origin==='https://test.local'){
     if(pathname==='/')return route.fulfill({path:'index.html'});
     if(['/data/live-index334.json','/data/sakamichi-nsetlist.csv'].includes(pathname))return route.fulfill({path:pathname.slice(1)});
    }
    return route.abort();
   });
   await page.goto('https://test.local/');
   await page.fill('#setoliArtist','乃木坂');
   await page.fill('#setoliDate','2022-08-30');
   await page.click('#setoliTransferBtn');
   await page.waitForSelector('dialog[open]');
   const dialog=page.locator('dialog[open]');
   const summary=await dialog.innerText();
   assert.ok(summary.includes('推奨 33曲')&&!summary.includes('曲目に相違があります'));
   page.on('dialog',d=>d.accept());
   await dialog.getByRole('button',{name:'転記する',exact:true}).click();
   await page.getByText(/転記完了：33曲/).first().waitFor({state:'attached'});
   const saved=()=>page.evaluate(()=>JSON.parse(localStorage.getItem('liveLogAddedExpenses')||'[]').find(x=>x.date==='2022-08-30'&&x.artist==='乃木坂')?.setlist);
   const before=await saved();
   assert.equal(before.split('\n').length,34);
   assert.equal(before.split('\n')[30],'ENCORE');
   await page.reload();
   assert.equal(await saved(),before);
   assert.deepEqual(errors,[]);
   console.log('PASS336',width,'preview, transfer and reload');
   await page.close();
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
