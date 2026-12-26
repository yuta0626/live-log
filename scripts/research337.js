/* LIVE LOG research envelope v1; no network or storage side effects in validation. */
(function(root){
'use strict';
const sections=['main','encore','encore2'];
const statuses=['confirmed','candidate','hold'];
const confidences=['high','medium','low','hold'];
const results=['full','normalized','order','partial','unordered','different','found','failed'];
function str(v,label,required=false,max=1000){
 if(v==null&&!required)return '';
 if(typeof v!=='string'||v.length>max||/[\x00-\x1f\x7f]/.test(v)||required&&!v.trim())throw Error(label+' の形式が不正です');
 return v.trim();
}
function artist(v){
 const a=str(v,'アーティスト',true,120),n=a.normalize('NFKC').toLowerCase().replace(/[\s・]/g,'');
 if(['bump','bumpofchicken','boc','バンプ','バンプオブチキン'].includes(n))return 'BUMP';
 if(['乃木坂','乃木坂46','nogizaka','nogizaka46','のぎざか','のぎざか46'].includes(n))return '乃木坂';
 return a;
}
function date(v){
 const m=str(v,'公演日',true,30).match(/^(\d{4})[-/.年](\d{1,2})[-/.月](\d{1,2})日?$/);
 if(!m)throw Error('公演日が不正です');
 const s=m[1]+'-'+m[2].padStart(2,'0')+'-'+m[3].padStart(2,'0'),d=new Date(s+'T00:00:00Z');
 if(!Number.isFinite(+d)||d.toISOString().slice(0,10)!==s||m[1]==='0000')throw Error('存在しない公演日です');
 return s;
}
function url(v,label){
 if(v==null||v==='')return '';
 const u=new URL(str(v,label,true,2000));
 if(u.protocol!=='https:'||u.username||u.password)throw Error(label+' はHTTPS URLを指定してください');
 return u.href;
}
function choice(v,values,label){if(!values.includes(v))throw Error(label+' が不正です');return v;}
function arr(v,label,max=1000){if(!Array.isArray(v)||v.length>max)throw Error(label+' の配列が不正です');return v;}
function host(v){return new URL(v).hostname.toLowerCase().replace(/^www\./,'');}
function validate(v,{trusted=false}={}){
 if(!v||typeof v!=='object'||Array.isArray(v))throw Error('公演データが不正です');
 const a=artist(v.artist),d=date(v.date),showId=str(v.showId,'公演識別子',true,120);
 const confidence=choice(v.confidence,confidences,'信頼性'),status=choice(v.status,statuses,'確認状態');
 let prev=0;
 const songs=arr(v.songs,'曲目',500).map((s,i)=>{
  if(!s||typeof s!=='object')throw Error('曲目 '+(i+1)+' が不正です');
  const title=str(s.title,'曲名',true,300);
  if(/^(?:本編|アンコール|ダブルアンコール|ENCORE|DOUBLE\s*ENCORE|W\s*ENCORE|MAIN\s*SET)$/i.test(title))throw Error('区分見出しは曲名にできません');
  if(s.order!==i+1)throw Error('演奏順は1から連番にしてください');
  const section=choice(s.section,sections,'本編・アンコール区分'),n=sections.indexOf(section);
  if(n<prev||n>prev+1||(i===0&&n!==0))throw Error('アンコール区分の順序が不正です');prev=n;
  return {order:i+1,title,section,rawTitle:str(s.rawTitle,'原曲名',false,300),articleNumber:str(s.articleNumber,'記事番号',false,50),medley:str(s.medley,'メドレー',false,100),version:str(s.version,'演奏形式',false,100)};
 });
 if(!songs.length&&status!=='hold')throw Error('曲目がありません');
 const sources=arr(v.sources??[],'情報源',500).map(s=>{
  if(!s||typeof s!=='object')throw Error('情報源が不正です');
  const result=choice(s.result,results,'比較結果'),u=url(s.url,'情報源URL');
  if(!u)throw Error('情報源URLがありません');
  const count=s.count??null,rawCount=s.rawCount??null;
  for(const n of [count,rawCount])if(n!==null&&(!Number.isInteger(n)||n<0||n>10000))throw Error('取得曲数が不正です');
  if(['full','normalized','order'].includes(result)&&count!==songs.length)throw Error('一致資料の曲数が推奨曲数と異なります');
  return {url:u,name:str(s.name,'情報源名',false,150),result,count,rawCount,originUrl:url(s.originUrl,'転載元URL'),detail:str(s.detail,'比較根拠',false,2000)};
 });
 const notes=(x,label)=>arr(x??[],label,500).map(t=>str(t,label,true,2000));
 const unresolved=notes(v.unresolved,'未解決事項'),differences=notes(v.differences,'相違点');
 const evidence=sources.filter(s=>['full','normalized'].includes(s.result)),votes=new Set(evidence.map(s=>host(s.originUrl||s.url)));
 const out={artist:a,date:d,showId,id:JSON.stringify([a,d,showId]),liveName:str(v.liveName,'公演名'),venue:str(v.venue,'会場'),prefecture:str(v.prefecture,'都道府県'),showLabel:str(v.showLabel,'公演区分'),officialUrl:url(v.officialUrl,'公式参照URL'),logoUrl:url(v.logoUrl,'ロゴURL'),logoSourceUrl:url(v.logoSourceUrl,'ロゴ参照URL'),confidence,status,songs,sources,differences,unresolved,reviewedAt:str(v.reviewedAt,'調査日時',false,60)};
 if(out.logoUrl&&(!out.logoSourceUrl||!out.officialUrl))throw Error('ロゴには公式参照URLと画像取得元URLが必要です');
 if(trusted&&v.userReview){out.userReview={reason:str(v.userReview.reason,'確認理由',true,1000),at:str(v.userReview.at,'確認日時',true,60)};}
 if(status==='confirmed'&&confidence==='high'&&votes.size<2&&!out.userReview)throw Error('高信頼の確定には異なる2情報源以上の全曲順・アンコール一致が必要です');
 return out;
}
function counts(c){
 const group=(f)=>new Set(c.sources.filter(f).map(s=>host(s.originUrl||s.url))).size;
 return {found:group(()=>true),obtained:group(s=>!['found','failed'].includes(s.result)),raw:group(s=>s.result==='full'),order:group(s=>['full','normalized','order'].includes(s.result)),complete:group(s=>['full','normalized'].includes(s.result)),boundaryUnknown:group(s=>s.result==='order'),partial:group(s=>s.result==='partial'),unordered:group(s=>s.result==='unordered'),different:group(s=>s.result==='different'),failed:group(s=>s.result==='failed')};
}
function eligible(c){return c.status!=='hold'&&!c.unresolved.length&&c.songs.length>0&&(!!c.userReview||c.status==='confirmed'&&c.confidence==='high'&&counts(c).complete>=2&&!c.sources.some(s=>s.result==='different'&&!s.detail));}
const rank=c=>c.userReview?3:eligible(c)?2:0;
function envelope(v,opts){if(v?.schemaVersion!==1)throw Error('スキーマバージョン1が必要です');return arr(v.concerts??(v.concert?[v.concert]:[]),'公演',500).map(x=>validate(x,opts));}
function parse(text,context={}){
 const t=text.trim();if(!t)throw Error('データを貼り付けてください');
 if(t.length>2000000)throw Error('入力が大きすぎます。分割して取り込んでください');
 if(/^[{`[]/.test(t)){
  const cleaned=t.replace(/^```(?:json)?\s*\n/i,'').replace(/\n```$/,'');
  const v=JSON.parse(cleaned);if(v?.schemaVersion!==1)throw Error('スキーマバージョン1が必要です');
  const rows=arr(v.concerts??(v.concert?[v.concert]:[]),'公演',500);
  if(!rows.length)throw Error('公演がありません');
  return rows.map((x,i)=>{try{return {concert:validate(x)}}catch(e){return {error:'公演 '+(i+1)+'：'+e.message}}});
 }
 const info={artist:context.artist,date:context.date,showId:context.showId||'single',confidence:'medium',status:'candidate',songs:[],sources:[]};let section='main';
 const fields={'アーティスト':'artist','公演日':'date','日付':'date','公演区分':'showId','公演名':'liveName','ライブ名':'liveName','会場':'venue','都道府県':'prefecture'};
 for(const raw of t.split(/\r?\n/)){
  const line=raw.trim();if(!line)continue;
  const m=line.match(/^([^:：]+)[:：]\s*(.+)$/);
  if(m&&fields[m[1]]){if(info.songs.length)throw Error('複数公演はJSONで取り込んでください');info[fields[m[1]]]=m[2];continue;}
  const heading=line.replace(/^[【\[]|[】\]]$/g,'').trim();
  if(/^(本編|MAIN SET)$/i.test(heading)){section='main';continue;}
  if(/^(アンコール|ENCORE)$/i.test(heading)){section='encore';continue;}
  if(/^(ダブルアンコール|DOUBLE ENCORE|W ENCORE)$/i.test(heading)){section='encore2';continue;}
  info.songs.push({order:info.songs.length+1,title:line.replace(/^\d{1,3}[.．、)]\s*/,'').trim(),section});
 }
 return [{concert:validate(info)}];
}
function merge(old,next,replace=false){
 const rows=[...old],idx=rows.findIndex(c=>c.id===next.id);
 if(idx<0){rows.push(next);return rows;}
 const prev=rows[idx];if(JSON.stringify(prev)===JSON.stringify(next))return rows;
 if(rank(prev)>rank(next))throw Error('確認済みデータを根拠の弱いデータで上書きできません');
 if(!replace)throw Error('同一公演の既存データがあります。差分確認・更新の承認が必要です');
 rows[idx]=next;return rows;
}
function resolveTarget(c,records){
 const same=records.filter(x=>x.artist===c.artist&&String(x.date).slice(0,10).replace(/\//g,'-')===c.date);
 const exact=same.filter(x=>x.researchShowId337===c.showId);
 if(exact.length===1)return {current:exact[0],count:same.length};
 if(exact.length>1||same.length>1&&same.some(x=>!x.researchShowId337))throw Error('同日複数実績の区分が不明です。対象を特定できません');
 if(same.length===1&&!same[0].researchShowId337){
  if(c.showId!=='single')throw Error('既存実績に公演区分がありません。別公演への誤転記防止のため保留');
  return {current:same[0],count:1};
 }
 if(same.length&&c.showId==='single')throw Error('同日公演の区分を指定してください');
 if(same.some(x=>x.researchShowId337==='single'))throw Error('同日の既存実績が単一公演扱いです。区分確認が必要です');
 return {current:null,count:same.length};
}
const api={sections,validate,envelope,parse,counts,eligible,rank,merge,artist,date,resolveTarget};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.LLResearch337=api;
})(typeof globalThis!=='undefined'?globalThis:this);
