/* UI uses only text nodes for pasted data; saving reuses transactional transfer. */
const researchKey337='liveLogResearch337';
function localResearch337(){const raw=localStorage.getItem(researchKey337);return raw===null?[]:LLResearch337.envelope(JSON.parse(raw),{trusted:true});}
async function sharedResearch337(){
 const response=await fetch('./data/researched-setlists337.json',{cache:'no-cache'});
 if(!response.ok)throw Error('公開DBを読み込めません');
 return LLResearch337.envelope(await response.json());
}
function saveResearch337(c,replace){
 const before=localStorage.getItem(researchKey337),rows=LLResearch337.merge(localResearch337(),c,replace),value=JSON.stringify({schemaVersion:1,concerts:rows});
 if(localStorage.getItem(researchKey337)!==before)throw Error('別画面でDBが更新されました');
 try{localStorage.setItem(researchKey337,value);if(localStorage.getItem(researchKey337)!==value)throw Error('保存照合失敗');}
 catch(e){if(before===null)localStorage.removeItem(researchKey337);else localStorage.setItem(researchKey337,before);throw e;}
}
function targetResearch337(c){return LLResearch337.resolveTarget(c,allExpenses.map(x=>({...x,date:normalizeDate(x.date)})));}
function preparedResearch337(c){return c.songs.map(s=>({raw:s.rawTitle||s.title,clean:s.title,registered:registeredComparisonSongTitle(s.title,c.artist)}));}
function transferResearch337(c,expectedTarget){
 if(!LLResearch337.eligible(c))throw Error('根拠不足・未確認のため転記できません');
 const t=targetResearch337(c);
 if((t.current?._id||null)!==expectedTarget)throw Error('確認時から対象実績が変わりました');
 return commitSearchTransfer290({artist:c.artist,date:c.date,result:{recommendation:{songs:c.songs.map(s=>s.title)}},officialResult:{liveName:c.liveName,venue:c.venue,prefecture:c.prefecture},existingCount:t.count,targetId:expectedTarget,ai337:c},c.logoUrl);
}
function dialogResearch337(inputRows=null){
 const dialog=document.createElement('dialog');dialog.style.cssText='box-sizing:border-box;width:min(94vw,800px);max-height:88vh;overflow:auto;padding:16px;border:1px solid #454b55;border-radius:12px;background:#20242b;color:#e2e5e9;font:14px/1.6 system-ui,sans-serif';
 const add=(p,tag,txt)=>{const n=document.createElement(tag);if(txt!==undefined)n.textContent=txt;p.append(n);return n;};
 const btn=(p,title,fn)=>{const n=add(p,'button',title);n.type='button';n.className='secondary-btn';n.style.margin='4px';n.addEventListener('click',fn);return n;};
 add(dialog,'h3','AI調査結果取り込み');
 const desc=add(dialog,'p','JSON v1、または選択した公演の曲名を1行ずつ貼り付けます。DB登録では実績を変更しません。');
 const input=add(dialog,'textarea');input.rows=7;input.style.cssText='width:100%;box-sizing:border-box;font-size:16px';input.placeholder='JSON または アーティスト：乃木坂46\n公演日：2025-01-01\n本編\n曲名\nアンコール\n曲名';
 const schema=add(dialog,'a','JSON形式・サンプル');schema.href='./RESEARCH337.md';schema.target='_blank';schema.rel='noopener noreferrer';
 const controls=add(dialog,'div'),out=add(dialog,'div'),status=add(dialog,'p','');status.setAttribute('aria-live','polite');
 let rows=[],ui=[];
 function show(list){
  rows=list;ui=[];out.replaceChildren();status.textContent='';
  if(!rows.length){add(out,'p','該当する公演データがありません。');return;}
  rows.forEach((entry,i)=>{
   const box=add(out,'section');box.style.cssText='border-top:1px solid #596171;padding:8px 0;overflow-wrap:anywhere';
   if(entry.error){add(box,'p',entry.error+'（保留）');return;}
   const c=entry.concert,counts=LLResearch337.counts(c),prep=preparedResearch337(c);
   let target,error='',existing=null;
   try{target=targetResearch337(c);existing=localResearch337().find(x=>x.id===c.id)||entry.sharedExisting||null;}catch(e){error=e.message;}
   const check=add(box,'input');check.type='checkbox';check.checked=!error&&LLResearch337.eligible(c);check.disabled=!!error;
   const text=add(box,'strong',' '+c.artist+' ／ '+c.date+' ／ '+c.showId+' ／ '+(c.liveName||'公演名未取得'));
   add(box,'div',[c.prefecture,c.venue,c.showLabel].filter(Boolean).join(' ／ ')||'会場・都道府県未取得');
   add(box,'div',c.songs.length+'曲 ／ 台帳一致 '+prep.filter(x=>x.registered).length+'曲 ／ 未照合 '+prep.filter(x=>!x.registered).length+'曲 ／ 信頼性 '+c.confidence+' ／ '+c.status);
   add(box,'div','補正前全曲順一致 '+counts.raw+'サイト ／ 補正後全曲順一致 '+counts.order+'サイト ／ 全曲順・アンコール一致 '+counts.complete+'サイト');
   add(box,'div','取得 '+counts.obtained+' ／ 部分 '+counts.partial+' ／ 順序不定 '+counts.unordered+' ／ 相違 '+counts.different+' ／ 失敗 '+counts.failed+' ／ 境界不明 '+counts.boundaryUnknown);
   add(box,'div',error|| (target.current?'既存実績：'+(target.current.liveName||'名称未登録')+'（変更前を下記で確認）':'新規実績候補'));
   if(c.officialUrl){const a=add(box,'a','公式公演情報');a.href=c.officialUrl;a.target='_blank';a.rel='noopener noreferrer';}
   if(c.logoUrl){const a=add(box,'a',' ロゴ画像・出所');a.href=c.logoSourceUrl;a.target='_blank';a.rel='noopener noreferrer';const image=btn(box,'公式画像を表示',()=>{const img=add(box,'img');img.src=c.logoUrl;img.referrerPolicy='no-referrer';img.alt=c.liveName||'公演ロゴ';img.style.cssText='display:block;max-width:100%;max-height:180px';image.disabled=true;});}
   const detail=add(box,'details');add(detail,'summary','曲順・比較根拠・変更前データ');
   let section='';for(const [j,s] of c.songs.entries()){if(section!==s.section){section=s.section;add(detail,'b',({main:'本編',encore:'アンコール',encore2:'ダブルアンコール'})[section]);}add(detail,'div',s.order+'. '+(prep[j].registered||s.title)+(prep[j].registered?'':'（未照合）')+(s.medley?' ／ '+s.medley:'')+(s.rawTitle&&s.rawTitle!==s.title?' ／ 原表記：'+s.rawTitle:''));}
   for(const s of c.sources){const p=add(detail,'div');const a=add(p,'a',s.name||s.url);a.href=s.url;a.rel='noopener noreferrer';a.target='_blank';add(p,'span','：'+s.result+' ／ '+(s.count??'不明')+'曲 '+s.detail);}
   for(const note of [...c.differences,...c.unresolved])add(detail,'p',note);
   if(target?.current)add(detail,'pre','現在：'+(target.current.setlist||'未登録')).style.whiteSpace='pre-wrap';
   if(existing)add(detail,'pre','登録済み：'+existing.songs.map(s=>s.title).join('\n')).style.whiteSpace='pre-wrap';
   const approval=add(box,'input');approval.type='text';approval.style.cssText='width:100%;font-size:16px';approval.placeholder='手動確認／競合更新の理由（必要時）';
   if(c.unresolved.length||c.status==='hold')approval.disabled=true;
   ui.push({c,check,target,error,existing,approval,box});
  });
 }
 if(inputRows){input.hidden=true;desc.textContent='調査済み公演を確認し、実績への反映を明示的に実行してください。';show(inputRows);}
 else btn(controls,'内容確認',async()=>{try{const list=LLResearch337.parse(input.value,{artist:document.getElementById('setoliArtist').value,date:document.getElementById('setoliDate').value,showId:document.getElementById('showHint332').value||'single'});let shared=[];try{shared=await sharedResearch337();}catch{}show(list.map(r=>r.concert?{...r,sharedExisting:shared.find(c=>c.id===r.concert.id)}:r));}catch(e){show([]);status.textContent=e.message;}});
 btn(controls,'全選択',()=>ui.forEach(r=>{if(!r.check.disabled)r.check.checked=true;}));
 btn(controls,'選択解除',()=>ui.forEach(r=>r.check.checked=false));
 function run(transfer){
  const selected=ui.filter(r=>r.check.checked&&!r.error);
  if(!selected.length){status.textContent='公演を選択してください';return;}
  if(!confirm(selected.length+'公演を'+(transfer?'実績へ転記':'調査DBへ登録')+'します。'+(transfer?'既存曲目の更新内容を確認しましたか？':'実績は変更しません。')))return;
  const result=[];
  for(const r of selected){
   try{
    let c=r.c,reason=r.approval.value.trim();
    if(reason&&!c.unresolved.length&&c.status!=='hold')c=LLResearch337.validate({...c,status:'confirmed',userReview:{reason,at:new Date().toISOString()}},{trusted:true});
    if(transfer){
     if(r.existing&&LLResearch337.rank(r.existing)>LLResearch337.rank(c))throw Error('確定データを弱い根拠で上書きできません');
     if(r.existing&&JSON.stringify(r.existing.songs)!==JSON.stringify(c.songs)&&!reason)throw Error('既存データとの相違を確認し理由を記入してください');
     result.push(c.date+' '+transferResearch337(c,r.target.current?._id||null));
    }else{
     if(r.existing&&LLResearch337.rank(r.existing)>LLResearch337.rank(c))throw Error('確定データを弱い根拠で上書きできません');
     saveResearch337(c,!!reason);result.push(c.date+' DB登録・保存照合完了');r.existing=c;
    }
    r.check.checked=false;
   }catch(e){result.push(r.c.date+' 保留：'+e.message);}
  }
  status.textContent=result.join('\n');status.style.whiteSpace='pre-wrap';
 }
 btn(controls,'選択公演をDB登録',()=>run(false));
 btn(controls,'選択公演を転記',()=>run(true));
 btn(controls,'端末DBをJSON出力',()=>{try{const blob=new Blob([JSON.stringify({schemaVersion:1,concerts:localResearch337()},null,2)],{type:'application/json'}),u=URL.createObjectURL(blob),a=document.createElement('a');a.href=u;a.download='LIVE_LOG_research337.json';a.click();URL.revokeObjectURL(u);}catch(e){status.textContent=e.message;}});
 btn(controls,'閉じる',()=>dialog.close());dialog.addEventListener('close',()=>dialog.remove());document.body.append(dialog);dialog.showModal();
}
async function lookupResearch337(){
 const button=document.getElementById('setoliTransferBtn'),status=document.getElementById('setoliStatus');
 if(button.disabled)return;button.disabled=true;
 try{
  const artist=LLResearch337.artist(document.getElementById('setoliArtist').value),date=LLResearch337.date(document.getElementById('setoliDate').value),hint=document.getElementById('showHint332').value.trim();
  const match=c=>c.artist===artist&&c.date===date&&(!hint||c.showId===hint||c.showLabel===hint);
  const local=localResearch337().filter(match);let shared=[],failed=false;try{shared=(await sharedResearch337()).filter(match);}catch{failed=true;}
  const grouped=new Map();
  for(const c of [...shared,...local]){
   const old=grouped.get(c.id);
   if(old?.status==='hold'&&old.unresolved.length&&!c.userReview){continue;}
   if(!old||LLResearch337.rank(c)>LLResearch337.rank(old))grouped.set(c.id,c);
   else if(LLResearch337.rank(c)===LLResearch337.rank(old)&&JSON.stringify(c.songs)!==JSON.stringify(old.songs))grouped.set(c.id,{...c,status:'hold',unresolved:[...c.unresolved,'公開DBと端末DBの曲順が競合']});
  }
  if(grouped.size){dialogResearch337([...grouped.values()].map(concert=>({concert})));status.textContent='調査済みデータを表示しました。';return;}
  if(!hint){
   const current=allExpenses.filter(x=>x.artist===artist&&normalizeDate(x.date)===date);
   if(current.length<=1){
    let cached=cachedSnapshot327(JSON.parse(localStorage.getItem('liveLogLastSearchResult277')||'null'),artist,date,current);
    if(!cached){
     const response=await fetch('./data/live-index334.json',{cache:'no-cache'}).catch(()=>null);
     if(response?.ok){const index=await response.json(),saved=[...(index.searches||[])].reverse().find(x=>resolveLivelogArtist(x.artist)===artist&&x.date===date&&x.sources?.some(y=>y.songs?.length));
      if(saved&&(!index.schedule?.[date]?.length||artist!=='乃木坂')){saved.tourSE332=tourEvidence332(saved,index.searches);cached=cachedSnapshot327({artist,date,result:scope332(saved,''),officialResult:saved.officialPerformance,officialStatus:saved.officialStatus,officialTrace:saved.officialTrace,fallbackPerformance:saved.fallbackPerformance},artist,date,current);}
     }
    }
    if(cached){showSavedSearchResult(cached);status.textContent='保存済み比較結果を表示しました。外部検索なし。';return;}
   }
  }
  status.textContent=(failed?'公開DB未取得。':'')+'確認済みデータがありません。「AI調査結果取り込み」で登録するか、旧検索を明示的に実行してください。';
 }catch(e){status.textContent=e.message;}finally{button.disabled=false;}
}
