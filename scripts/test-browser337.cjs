const {chromium}=require('playwright-core'),assert=require('node:assert/strict');
const core=(artist,date,songs,split,urls)=>({artist,date,showId:'single',status:'confirmed',confidence:'high',songs:songs.map((title,i)=>({order:i+1,title,section:i<split?'main':'encore'})),sources:urls.map((url,i)=>({url,result:i?'normalized':'full',count:songs.length}))});
const bump=core('BUMP OF CHICKEN','2023-03-18','アカシア|グングニル|天体観測|なないろ|才悩人応援歌|クロノスタシス|Flare|66号線|ベル|新世界|SOUVENIR|Gravity|スノースマイル|サザンクロス|GO|ray|fire sign|embrace|虹を待つ人'.split('|'),17,['https://lyfe8.com/bump23bethere/','https://www.yawarakai.com/102200']);
const nogi=core('乃木坂46','2023-05-17','ここにはないもの|ありがちな恋愛|制服のマネキン|ハウス！|ダンケシェーン|私、起きる。|のような存在|僕のこと、知ってる？|扇風機|あの日 僕は咄嗟に嘘をついた|Hard to say|Another Ghost|Threefold choice|サヨナラ Stay with me|路面電車の街|他の星から|空扉|全部　夢のまま|Wilderness world|インフルエンサー|深読み|いつかできるから今日できる|あらかじめ語られるロマンス|ジコチューで行こう!|君に叱られた|裸足でSummer|Sing Out!|キャラバンは眠らない|他人のそら似|これから|乃木坂の詩'.split('|'),27,['https://news.joysound.com/article/525073','https://makeitmetal.jp/live/nogizaka46-setlist-20230517/']);
(async()=>{
 nogi.sources.forEach(s=>s.result='normalized');bump.sources.forEach(s=>s.result='full');
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
 try{for(const width of [1280,390]){
  const page=await browser.newPage({locale:'ja-JP',viewport:{width,height:800}}),errors=[],requests=[];
  page.on('pageerror',e=>errors.push(e.message));page.on('dialog',d=>d.accept());
  await page.route('**/*',route=>{const {origin,pathname}=new URL(route.request().url());if(origin==='https://test.local'){
   if(pathname==='/')return route.fulfill({path:'index.html'});
   if(['/scripts/research337.js','/scripts/research-ui337.js','/data/researched-setlists337.json','/data/live-index334.json','/data/sakamichi-nsetlist.csv'].includes(pathname))return route.fulfill({path:pathname.slice(1)});
  }else if(!/\.(?:jpg|jpeg|png|webp)/i.test(pathname))requests.push(route.request().url());return route.abort();});
  await page.goto('https://test.local/');
  await page.click('#researchImport337');
  const dlg=page.locator('dialog[open]');
  await dlg.locator('textarea').fill(JSON.stringify({schemaVersion:1,concerts:[bump,nogi,{...bump,date:'invalid'}]}));
  await dlg.getByRole('button',{name:'内容確認'}).click();
  await dlg.getByText(/補正後全曲順一致 2サイト/).first().waitFor();
  assert.ok((await dlg.innerText()).includes('補正後全曲順一致 2サイト'));
  assert.ok((await dlg.innerText()).includes('公演 3'));
  await dlg.getByRole('button',{name:'選択公演をDB登録'}).click();
  assert.ok((await dlg.innerText()).includes('DB登録・保存照合完了'));
  assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem('liveLogResearch337')).concerts.length),2);
  assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem('liveLogAddedExpenses')||'[]').length),0);
  await dlg.getByRole('button',{name:'閉じる'}).click();
  await page.fill('#setoliArtist','乃木坂');await page.fill('#setoliDate','2023-05-17');await page.click('#setoliTransferBtn');
  await dlg.getByRole('button',{name:'選択公演を転記'}).click();
  assert.ok((await dlg.innerText()).includes('転記完了：31曲'));
  const saved=()=>page.evaluate(()=>{const rows=JSON.parse(localStorage.getItem('liveLogAddedExpenses')||'[]'),ovs=Object.values(JSON.parse(localStorage.getItem('liveLogExpenseOverrides')||'{}'));return [...rows,...ovs].find(x=>x.research337?.date==='2023-05-17')?.setlist;});
  const before=await saved();assert.equal(before.split('\n')[27],'ENCORE');
  await page.reload();assert.equal(await saved(),before);
  assert.deepEqual(errors,[]);
  console.log('337 browser passed',width,'BUMP+乃木坂 batch/invalid row/DB only/transfer/reload');
  await page.close();
 }}finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
