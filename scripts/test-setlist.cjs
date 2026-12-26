const assert=require('node:assert/strict');
const html=require('node:fs').readFileSync('index.html','utf8');
const code=html.slice(html.indexOf('function cleanSetlistPerformanceAnnotation('),html.indexOf('function registeredComparisonSongTitle('))+String.fromCharCode(10)+html.slice(html.indexOf('function commitSearchTransfer290('),html.indexOf('function showSavedSearchResult('));
const data=new Map(),noop=()=>{};
const env={URL,crypto,registeredComparisonSongTitle:t=>t,omitSetlistSong294:()=>false,
 allExpenses:[],savedSongMarks:{},lastUpdatedElement:null,refreshBackup248:noop,rebuildLiveIndex:noop,refreshStats:noop,renderLive:noop,renderSummaries:noop,renderSongs:noop,countSetlist294:s=>s.split('\n').length,
 localStorage:{getItem:k=>data.get(k)??null,setItem:(k,v)=>data.set(k,v),removeItem:k=>data.delete(k)}};
require('node:vm').runInNewContext(code,env);
const row=(host,s='ABCDEF',en=null)=>({url:'https://'+host+'.example/',eligibleForOrderComparison:true,songs:[...s],diagnosticSequence:{rows:[...s].map((title,i)=>({title,encore:i===en}))}});
const compare=(...sources)=>env.catalogueCompare305({sources},'BUMP');
const a=row('a','ABCDEFA',6),b=row('b','ABCDEFA',6),c=row('c');
for(const other of [c,row('www.a','ABCDEFA'),{...b,dateScopeUnverified:true},{...b,url:'bad'},row('b','BACDEFA')])
 assert.equal(compare(a,other).recommendation,null);
assert.equal(compare(a,b,row('c','ABCDEFZ'),row('d','ABCDEFZ')).recommendation,null);
assert.equal(compare(a,row('b','ABCDEFA',5)).recommendation.encoreStartIndex,null);
for(const [raw,expected] of [['アリア (初披露)','アリア'],['アリア（ライブ初披露）','アリア'],['孤独の合唱 *acoustic version','孤独の合唱'],['ダンデライオン *acoustic version','ダンデライオン']]) assert.equal(env.cleanSetlistPerformanceAnnotation(raw),expected);
const result=compare(a,b,c);
assert.match(result.sources[2].comparisonDetail,/不足：A/);
assert.equal(result.recommendation.encoreStartIndex,6);
const snap={artist:'BUMP',date:'2023-01-01',existingCount:0,result};
env.commitSearchTransfer290(snap);
assert.equal(JSON.parse(data.get('liveLogAddedExpenses'))[0].setlist,'A\nB\nC\nD\nE\nF\nENCORE\nA');
assert.equal(JSON.parse(data.get('liveLogTransferBackup290')).completed,true);
console.log('Setlist comparison and transfer passed');

const provisional={...b,eligibleForOrderComparison:false,parseMethod:'site-scoped-list',qualityStatus:'candidate: completeness unverified'};
const corroborate=(source,changes={})=>env.catalogueCompare305({
 sources:[a,source],pairwiseAlignment:[{urls:[a.url,source.url],diagnosticAlignment:{
  status:'song-order-aligned',count:7,encoreBoundary:'same',...changes
 }}]
},'乃木坂').recommendation;
assert.equal(corroborate(provisional).encoreStartIndex,6);
assert.equal(corroborate(provisional).status,'recommended-for-review');
assert.equal(compare(a,provisional).recommendation,null);
for(const changes of [{dateScopeUnverified:true},{url:a.url},{qualityStatus:'navigation detected'},
 {diagnosticSequence:row('b','ABCDEFB',6).diagnosticSequence},
 {diagnosticSequence:row('b','ABCDEFA',5).diagnosticSequence}])
 assert.equal(corroborate({...provisional,...changes}),null);
for(const change of [{count:8},{encoreBoundary:'unknown'},{encoreBoundary:'different'}])
 assert.equal(corroborate(provisional,change),null);

env.imported={songs:{}};
env.registeredComparisonSongTitle=()=>'';
env.allExpenses.length=0;
data.clear();
const rawSite=(host,opts={})=>({...row(host),qualityStatus:'candidate: completeness unverified',
 songs:['Opening Track','曲２','3月9日','Torch','A + B','(EN)Last'],...opts});
const direct=(...sources)=>env.catalogueCompare305({sources},'別のバンド');
const one=rawSite('one'),two=rawSite('two');
const concert=direct(one,two,rawSite('three'));
assert.equal(concert.recommendation.supportCount,3);
assert.equal(concert.recommendation.encoreStartIndex,5);
for(const altered of [{dateScopeUnverified:true},{eligibleForOrderComparison:false},{url:one.url},
 {songs:one.songs.slice().reverse()},{songs:one.songs.slice(1)},{qualityStatus:'navigation detected'}])
 assert.equal(direct(one,rawSite('two',altered)).recommendation,null);
const inverse={songs:one.songs.slice().reverse()};
assert.equal(direct(one,two,rawSite('x',inverse),rawSite('y',inverse)).recommendation,null);
env.commitSearchTransfer290({artist:'別のバンド',date:'2017-10-03',existingCount:0,result:concert});
assert.equal(JSON.parse(data.get('liveLogAddedExpenses'))[0].setlist,'Opening Track\n曲２\n3月9日\nTorch\nA + B\nENCORE\nLast');
assert.deepEqual(JSON.parse(data.get('liveLogSongMarks')),{});
const policy='const localHold=new Set(),rankPhotos=()=>{};'+html.slice(html.indexOf(' const hasNogizakaEvidence='),html.indexOf(' const saveExcluded='));
const display=new Function('policyReady','approved','preferred','metadata','isExcluded','confirmed','verified=new Set()',policy+';return canDisplay');
const photo=ready=>display(ready,new Set(['old','blocked','other','unknown','cover','shared','festival','https://www.nogizaka46.com/files/a.jpg','https://nogizaka46.com.invalid/a.jpg']),new Set(['new']),new Map([['old',{title:'乃木坂46 ライブ'}],['new',{title:'乃木坂４６ メンバーの休日'}],['blocked',{title:'乃木坂46'}],['other',{title:'日向坂46'}],['cover',{title:'乃木坂46の曲を歌うAKB48'}],['shared',{title:'乃木坂46と櫻坂46'}],['festival',{title:'乃木坂46、イコラブなど豪華４組集合'}]]),u=>u==='blocked',new Set());
assert.ok(photo(true)('old')&&photo(true)('new'));
for(const url of ['blocked','other','unreviewed','unknown','cover','shared','festival','https://nogizaka46.com.invalid/a.jpg'])assert.equal(photo(true)(url),false);
assert.ok(photo(true)('https://www.nogizaka46.com/files/a.jpg'));
assert.equal(photo(false)('old'),false);
console.log('Cross-artist comparison and photo policy passed');

const merge=html.slice(html.indexOf('  for(const u of feedback.urls)'),html.indexOf('  policyReady=true;'));
const decide=new Function('feedback','review','approved','autoExcluded','reviewReasons','metadata','manualLikes=new Set()','verified=new Set()','submitted=new Set()',merge+';return [...approved].filter(u=>!autoExcluded.has(u))');
const simulate=enabled=>decide({preferred:['manual'],urls:['removed']},
 {preferenceGate:enabled,autoApproved:['auto','removed','pending','rejected','blog'],pending:[{src:'pending'}],candidates:[{src:'rejected',autoExclude:true}]},
 new Set(),new Set(),new Map(),new Map(['auto','removed','pending','rejected'].map(u=>[u,{title:'乃木坂46 ブログ'}])));
assert.deepEqual(simulate(true),['manual','auto','blog']);
assert.deepEqual(simulate(false),['manual']);

const classify=new Function('approved','preferred','verified','confirmed','excluded','autoExcluded','submitted',
 'const policyReady=true,metadata=new Map(),isExcluded=u=>excluded.has(u)||autoExcluded.has(u);'+policy+';return photoGroup');
const labels=classify(new Set(['ok','blocked']),new Set(['local']),new Set(['ok','blocked']),new Set(['local']),new Set(['new','blocked']),new Set(['blocked','historic']),new Set(['blocked']));
assert.deepEqual(['ok','local','new','blocked','historic','unknown'].map(labels),['active','active','recent','excluded','excluded','held']);
console.log('Photo status filters passed');

const exercise=new Function('preferred','confirmed','excluded','autoExcluded','verified','approved','submitted','localStorage','ui',
 'const preferredKey="preferred",confirmedKey="confirmed",exclusionKey="excluded",policyReady=true,metadata=new Map(),selected=new Set(),root={querySelectorAll:()=>[]},draw=()=>{},isExcluded=u=>excluded.has(u)||autoExcluded.has(u);let undo=null;'+policy+
 'return {adoptPhoto,photoGroup,feedbackData,remove:u=>commitChoice({...snapshot(),excluded:new Set([u])},""),undo:()=>commitChoice(undo,"",false)}');
const photoStore=new Map(),demo=exercise(...Array.from({length:7},()=>new Set()),{getItem:k=>photoStore.get(k)??null,setItem:(k,v)=>photoStore.set(k,v)},()=>({}));
demo.adoptPhoto('manual',{naturalWidth:0});
assert.equal(demo.photoGroup('manual'),'held');
demo.adoptPhoto('manual',{naturalWidth:320});
assert.equal(demo.photoGroup('manual'),'active');
assert.deepEqual(demo.feedbackData().confirmedNogizaka,['manual']);
demo.remove('manual');
assert.equal(demo.photoGroup('manual'),'recent');
assert.deepEqual(demo.feedbackData().preferred,[]);
demo.undo();
assert.equal(demo.photoGroup('manual'),'active');
console.log('One-click adoption, exclusion and undo passed');

const rankCode=html.slice(html.indexOf(' function rankPhotos(){'),html.indexOf(' const hasNogizakaEvidence='));
const rank=new Function('preferred','excluded','manualLikes','approved','fingerprints',
 "const urls=['a','b','c'],seen=new Set(urls),submitted=new Set(),localHold=new Set(),weights=new Map(),metadata=new Map([['a',{title:'ライブ'}],['b',{title:'ライブ'}]]);let bag=['c','b','a'];"+rankCode+';return {bag,localHold}');
const auto=new Set(['a','b','c']), hashes={a:{hash:'001000000000000f'},b:{hash:'0000000000000000'}};
assert.deepEqual(rank(new Set(['a']),new Set(),new Set(),auto,hashes).bag,['a','c','b']);
assert.ok(rank(new Set(),new Set(['a']),new Set(),auto,hashes).localHold.has('b'));
assert.ok(!rank(new Set(),new Set(['a']),new Set(['b']),auto,hashes).localHold.has('b'));

const mix=new Function('metadata',html.slice(html.indexOf(' function photoTopic('),html.indexOf(' function orderPhotos('))+';return diversePhotos;');
const diversify=mix(new Map(['乃木坂46 13th YEAR BIRTHDAY LIVE','乃木坂46 13周年ライブ 東京','乃木坂46 12th YEAR BIRTHDAY LIVE','乃木坂46 休日','乃木坂46 オフショット'].map((title,i)=>[String(i),{title}])));
const mixed=diversify(['0','1','2','3','4']);
assert.deepEqual(mixed,['0','3','4','2','1']);
console.log('Event and theme diversity passed');


// ver.325: exercise production storage hydration and grouped transfer, including reload.
const vm=require('node:vm');
const hydrate=html.slice(html.indexOf('const savedLiveNames=safeLoad'),html.indexOf('const artistColors='));
const initial=[{artist:'BUMP',date:'2016-07-16',ticket:8000,setlist:'old',note:'one'},{artist:'BUMP',date:'2016-07-17',ticket:9000,setlist:'other'}];
const storage=new Map([['liveLogExpenseGroups',JSON.stringify({g:{ids:['base-0','base-1'],shared:{artist:'BUMP',liveName:'',venue:'',prefecture:'',tour:1000,transport:2000,lodging:3000,note:'shared'}}})],['liveLogAddedExpenses','[]'],['liveLogExpenseOverrides','{}'],['liveLogSongMarks',JSON.stringify({'BUMP::Old::2016-07-17':true})]]);
let redraw=0;
function groupContext(){
 const ctx={URL,crypto,imported:{expenses:initial},normalizeDate:x=>x,registeredComparisonSongTitle:t=>t,omitSetlistSong294:()=>false,lastUpdatedElement:null,refreshBackup248:noop,rebuildLiveIndex:()=>redraw++,refreshStats:()=>redraw++,renderLive:()=>redraw++,renderSummaries:()=>redraw++,renderSongs:()=>redraw++,countSetlist294:s=>s.split('\n').filter(x=>x!=='ENCORE').length,localStorage:{getItem:k=>storage.get(k)??null,setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)}};
 ctx.safeLoad=(k,d)=>JSON.parse(storage.get(k)??JSON.stringify(d));
 vm.createContext(ctx);vm.runInContext(hydrate+code+'\n globalThis.rows=allExpenses;globalThis.groups=expenseGroups;',ctx);
 return ctx;
}
let groupEnv=groupContext();
let groupSnap={artist:'BUMP',date:'2016-07-16',existingCount:1,targetId:'base-0',result,officialResult:{liveName:'Tour',venue:'Hall',prefecture:'Tokyo'}};
assert.match(groupEnv.commitSearchTransfer290(groupSnap),/まとめ設定/);
assert.equal(redraw,5);
assert.equal(groupEnv.rows[0].setlist,'A\nB\nC\nD\nE\nF\nENCORE\nA');
assert.equal(groupEnv.rows[1].setlist,'other');
assert.equal(groupEnv.rows[0].ticket,8000);
assert.equal(groupEnv.rows[1].ticket,9000);
assert.equal(groupEnv.groups.g.shared.tour,1000);
assert.equal(groupEnv.groups.g.shared.note,'shared');
assert.equal(groupEnv.groups.g.shared.liveName,'Tour');
assert.equal(JSON.parse(storage.get('liveLogSongMarks'))['BUMP::Old::2016-07-17'],true);
groupEnv=groupContext();
assert.equal(groupEnv.rows[0].setlist,'A\nB\nC\nD\nE\nF\nENCORE\nA');
assert.equal(groupEnv.rows[1].setlist,'other');
assert.equal(groupEnv.rows[1].liveName,'Tour');
assert.equal(groupEnv.rows[0]._groupId,'g');
assert.match(groupEnv.commitSearchTransfer290({...groupSnap,officialResult:{liveName:'Other name',venue:'Other hall'}}),/既存共通情報と異なる/);
assert.equal(groupContext().rows[0].liveName,'Tour');
assert.throws(()=>groupEnv.commitSearchTransfer290({...groupSnap,targetId:'base-1'}),/対象実績が変化/);
// Added event without an explicit ID uses the same legacy ID as startup.
storage.set('liveLogAddedExpenses',JSON.stringify([{artist:'BUMP',date:'2016-07-18',ticket:123,setlist:'old added'}]));
let g=JSON.parse(storage.get('liveLogExpenseGroups'));g.g.ids.push('added-0');storage.set('liveLogExpenseGroups',JSON.stringify(g));
groupEnv=groupContext();
groupEnv.commitSearchTransfer290({...groupSnap,date:'2016-07-18',targetId:'added-0'});
assert.equal(groupContext().rows[2].ticket,123);
assert.equal(groupContext().rows[2].setlist,'A\nB\nC\nD\nE\nF\nENCORE\nA');
assert.equal(groupContext().rows[2]._groupId,'g');
console.log('Grouped base/added transfer, shared fields, redraw, and reload passed');

// ver.326: production catalogue (not mocked), old snapshot, exact alias and completeness.
const productionCatalogue=JSON.parse(html.split('const imported=')[1].split(';\n')[0]);
const normalization=html.slice(html.indexOf('const setoliNormalize ='),html.indexOf('// 起動時に過去のセットリスト'));
const resolver=html.slice(html.indexOf('function isSetlistPlaceholder('),html.indexOf('async function fetchUffNogizakaSetlist('));
const productionCode=normalization+resolver+html.slice(html.indexOf('function commitSearchTransfer290('),html.indexOf('function showSavedSearchResult('));
const official='メロディーフラッグ',variant='メロディフラッグ';
const target=['GO','天体観測','ray','トーチ',official,'記念撮影','pinkie','友達の唄','三ツ星カルテット','You were here','アンサー','分別奮闘記','アリア','Butterfly','fire sign','リボン','ハルジオン','ガラスのブルース'];
const source326=(host,spelling=variant,boundary=16,extra=[])=>({url:'https://'+host+'.example/',eligibleForOrderComparison:true,qualityStatus:'candidate: completeness unverified',songs:target.flatMap((t,i)=>[...(i===5?extra:[]),(i>=boundary?'(EN)':'')+(i===4?spelling:t)])});
const raw326={sources:[source326('a'),source326('b'),source326('c',variant,Infinity),source326('d',official)]};
const old326={artist:'BUMP',date:'2017-09-16',existingCount:1,targetId:'base-0',result:{...raw326,recommendation:{songs:target.filter(x=>x!==official),encoreStartIndex:15}},prepared:[],transferFeedback:'転記完了：17曲'};
const store326=new Map([['liveLogExpenseGroups',JSON.stringify({g:{ids:['base-0','base-1'],shared:{artist:'BUMP',liveName:'',venue:'',prefecture:'',tour:1000,transport:2000,lodging:3000,note:'shared'}}})],['liveLogAddedExpenses','[]'],['liveLogExpenseOverrides','{}'],['liveLogSongMarks','{}']]);
const expenses326=[{artist:'BUMP',date:'2017-09-16',ticket:8000,setlist:'old'},{artist:'BUMP',date:'2017-09-17',ticket:9000,setlist:'other'}];
function context326(){
 const ctx={URL,crypto,imported:{...productionCatalogue,expenses:expenses326},normalizeDate:x=>x,omitSetlistSong294:(a,t)=>a==='BUMP'&&t==='星の鳥',lastUpdatedElement:null,refreshBackup248:noop,rebuildLiveIndex:noop,refreshStats:noop,renderLive:noop,renderSummaries:noop,renderSongs:noop,countSetlist294:s=>s.split('\n').filter(x=>x!=='ENCORE').length,localStorage:{getItem:k=>store326.get(k)??null,setItem:(k,v)=>store326.set(k,v),removeItem:k=>store326.delete(k)}};
 ctx.safeLoad=(k,d)=>JSON.parse(store326.get(k)??JSON.stringify(d));
 vm.createContext(ctx);vm.runInContext(hydrate+productionCode+'\n globalThis.rows=allExpenses;',ctx);return ctx;
}
let p326=context326();
assert.equal(p326.registeredComparisonSongTitle(variant,'BUMP'),official);
assert.equal(p326.registeredComparisonSongTitle(official,'BUMP'),official);
assert.equal(p326.registeredComparisonSongTitle(variant,'乃木坂'),'');
assert.equal(p326.registeredComparisonSongTitle('メロディ','BUMP'),'');
assert.equal(p326.registeredComparisonSongTitle('乗車券','BUMP'),'乗車権');
assert.equal(p326.registeredComparisonSongTitle('ray feat. HATSUNE MIKU','BUMP'),'ray');
p326.imported.songs.Test=[{title:'旗'},{title:'旗！'},{title:'メロディーフラッグ'}];
assert.equal(p326.registeredComparisonSongTitle('旗','Test'),'旗');
assert.equal(p326.registeredComparisonSongTitle('旗?','Test'),'');
assert.equal(p326.registeredComparisonSongTitle(variant,'Test'),'');
const updated326=p326.recompareSaved326(old326);
assert.deepEqual(Array.from(updated326.result.recommendation.songs),target);
assert.equal(updated326.result.recommendation.supportCount,4);
assert.equal(updated326.result.recommendation.encoreStartIndex,16);
assert.match(updated326.transferFeedback,/再比較後は未実行/);
assert.match(p326.commitSearchTransfer290(updated326),/転記完了：18曲/);
p326=context326();
assert.equal(p326.rows[0].setlist,[...target.slice(0,16),'ENCORE',...target.slice(16)].join('\n'));
assert.equal(p326.rows[0].ticket,8000);
assert.equal(p326.rows[1].setlist,'other');
assert.equal(p326.rows[0]._groupId,'g');
assert.equal(JSON.parse(store326.get('liveLogSongMarks'))['BUMP::'+official+'::2017-09-16'],true);
const unknown=p326.catalogueCompare305({sources:[source326('a',official,16,['未登録曲']),source326('b',official,16,['未登録曲']),source326('c',official,16,['未登録曲'])]},'BUMP').recommendation;
assert.equal(unknown.songs.length,19);
assert.equal(unknown.unmatchedSongs[0],'未登録曲');
const disputed=p326.catalogueCompare305({sources:[source326('a'),source326('b'),source326('c'),source326('d',official,16,['候補A']),{...source326('e',official),songs:[...source326('e',official).songs.slice(0,6),'候補A',...source326('e',official).songs.slice(6)]}]},'BUMP').recommendation;
assert.equal(disputed.completenessWarning,true);
assert.throws(()=>p326.commitSearchTransfer290({...updated326,result:{recommendation:disputed}}),/未解決/);
// A single event and a grouped event both survive storage hydration.
store326.set('liveLogExpenseGroups','{}');p326=context326();
assert.match(p326.commitSearchTransfer290(updated326),/18曲/);
assert.equal(context326().rows[0].setlist.split('\n').length,19);
console.log('Production title alias, unknowns, old snapshot, 18-song transfer and reload passed');
// Replay historical public extraction results when available in the repository; no HTTP.
const records=JSON.parse(require('node:fs').readFileSync('data/setlist-search-candidates.json','utf8')).searches;
if(process.env.SAVED_REPLAY)for(const r of JSON.parse(require('node:fs').readFileSync(process.env.SAVED_REPLAY,'utf8'))){const i=records.findIndex(x=>x.artist===r.artist&&x.date===r.date);if(i>=0)records[i]=r;else records.push(r);}
for(const row of records.filter(x=>['2017-09-16','2016-07-16','2023-05-17'].includes(x.date))){
 const artist=/乃木坂/.test(row.artist)?'乃木坂':'BUMP';
 const r=p326.catalogueCompare305(row,artist).recommendation;
 assert.equal(r?.songs.length,row.date==='2017-09-16'?18:row.date==='2023-05-17'?31:18);
 if(row.date==='2017-09-16'){assert.deepEqual(Array.from(r.songs),target);assert.equal(r.encoreStartIndex,16);}
}
console.log('Saved public concert replay passed');

// ver.327: public saved 2017-12-10 replay and guarded generic typing corrections.
const decTarget=['GO','天体観測','ray','宇宙飛行士への手紙','Ever Lasting lie','記念撮影','pinkie','花の名','三ツ星カルテット','You were here','アンサー','分別奮闘記','宝石になった日','虹を待つ人','fire sign','リボン','Merry Christmas','ガラスのブルース'];
const decSource=(h,wrong='Merry Christmas',boundary=16)=>({url:'https://'+h+'.example/',eligibleForOrderComparison:true,qualityStatus:'candidate: completeness unverified',songs:decTarget.map((t,i)=>(i>=boundary?'(EN)':'')+(i===16?wrong:t))});
const dec=[decSource('a'),decSource('b'),decSource('c','Merry Christmas',Infinity),decSource('d','Merry Chirstmas')];
let decResult=p326.catalogueCompare305({sources:dec},'BUMP');
assert.deepEqual(Array.from(decResult.recommendation.songs),decTarget);
assert.equal(decResult.recommendation.supportCount,4);
assert.equal(decResult.recommendation.encoreStartIndex,16);
assert.equal(decResult.recommendation.typoCorrections[0].from,'Merry Chirstmas');
assert.equal(decResult.recommendation.typoCorrections[0].supportHosts.length,3);
assert.equal(decResult.recommendation.extraCandidates.length,0);
assert.equal(p326.catalogueCompare305({sources:[dec[0],dec[3]]},'BUMP').sources[1].typoCorrections.length,0);
assert.equal(p326.catalogueCompare305({sources:[dec[0],{...dec[1],url:dec[0].url},dec[3]]},'BUMP').sources[2].typoCorrections.length,0);
assert.equal(p326.catalogueCompare305({sources:[dec[0],dec[1],decSource('d','Merry Chirstmas',15)]},'BUMP').sources[2].typoCorrections.length,0);
for(const bad of ['Merry Chirstmas','Merry Christma','Merry Christmass','Merry Xhristmas'])assert.ok(p326.oneTypingEdit327(bad,'Merry Christmas'));
assert.ok(!p326.oneTypingEdit327('GO','NO'));
const knownOther={title:'Merry Chirstmas'};p326.imported.songs.BUMP.push(knownOther);
assert.equal(p326.catalogueCompare305({sources:dec},'BUMP').sources[3].typoCorrections.length,0);
p326.imported.songs.BUMP.pop();
const ambiguous={title:'Merry Chirstmase'};p326.imported.songs.BUMP.push(ambiguous);
assert.equal(p326.catalogueCompare305({sources:dec},'BUMP').sources[3].typoCorrections.length,0);
p326.imported.songs.BUMP.pop();
assert.ok(p326.cachedSnapshot327({artist:'BUMP',date:'2017-12-10',result:{sources:dec},officialResult:{liveName:'Tour'}},'BUMP','2017-12-10',[]).cacheReplay);
assert.ok(p326.cachedSnapshot327({artist:'BUMP',date:'2017-12-10',result:{sources:[dec[0],dec[1]]},officialResult:{liveName:'Tour'}},'BUMP','2017-12-10',[])?.cacheReview);
// Run the actual saved data when present, not a live request.
for(const row of records.filter(x=>x.artist==='BUMP'&&x.date==='2017-12-10')){
 const r=p326.catalogueCompare305(row,'BUMP').recommendation;
 assert.deepEqual(Array.from(r.songs),decTarget);assert.equal(r.supportCount,4);assert.equal(r.encoreStartIndex,16);
}
console.log('Safe contextual typo correction, cache eligibility and December concert passed');
// Verify same-date standard search can return saved evidence without dispatch, and December grouped save/reload.
expenses326[0].date='2017-12-10';expenses326[1].date='2017-12-11';
store326.set('liveLogExpenseGroups',JSON.stringify({g:{ids:['base-0','base-1'],shared:{artist:'BUMP',liveName:'',venue:'',prefecture:'',tour:1000,transport:2000,lodging:3000,note:'shared'}}}));
p326=context326();
const decSnapshot={artist:'BUMP',date:'2017-12-10',existingCount:1,targetId:'base-0',result:decResult,officialResult:{liveName:'Tour'}};
assert.match(p326.commitSearchTransfer290(decSnapshot),/18曲/);
assert.equal(context326().rows[0].setlist,[...decTarget.slice(0,16),'ENCORE',...decTarget.slice(16)].join('\n'));
assert.equal(context326().rows[1].setlist,'other');
assert.equal(context326().rows[0].ticket,8000);
assert.equal(JSON.parse(store326.get('liveLogSongMarks'))['BUMP::Merry Christmas::2017-12-10'],true);
const controls={setoliArtist:{value:'BUMP'},setoliDate:{value:'2017-12-10'},setoliTransferBtn:{disabled:false},setoliStatus:{textContent:''}};
let presented=null;
Object.assign(p326,{document:{getElementById:k=>controls[k]},resolveLivelogArtist:x=>x,sessionStorage:{getItem:()=>null},workflowOrigin:'https://example.com',workflowConnected:()=>false,startWorkflowLogin:()=>{throw Error('cache should not require sign-in');},workflowRequest:()=>{throw Error('cache should not request server');},fetch:()=>{throw Error('cache should not fetch');},showSavedSearchResult:x=>{presented=x;}});
store326.set('liveLogLastSearchResult277',JSON.stringify({...decSnapshot,result:{sources:dec}}));
vm.runInContext(html.slice(html.indexOf('async function fetchSetoliAndTransfer(additional=false)'),html.indexOf('const workflowOrigin=')),p326);
p326.fetchSetoliAndTransfer().then(()=>{assert.ok(presented?.cacheReplay);assert.match(controls.setoliStatus.textContent,/新規検索0回/);console.log('Cache-first UI skips dispatch and login; December grouped save passed');}).catch(e=>{console.error(e);process.exitCode=1;});
// ver.328: replay the actual saved July concert when present.
for(const row of records.filter(x=>x.artist==='BUMP'&&x.date==='2019-07-13')){
 const computed=p326.catalogueCompare305(row,'BUMP'),r=computed.recommendation;
 console.log('July replay:',r?.songs.length,r?.supportCount,r?.encoreStartIndex,r?.extraCandidates);
 assert.equal(r?.songs.length,19);assert.equal(r.supportCount,row.sources.some(x=>x.url.includes('kerorin1010.com'))?3:2);assert.equal(r.encoreStartIndex,17);
 assert.equal(r.songs[8],'真っ赤な空を見ただろうか');assert.ok(r.extraCandidates.some(x=>x.title==='ダンデライオン'));
 assert.ok(computed.sources.some(x=>x.partialExtraction328));
 assert.ok(p326.cachedSnapshot327({artist:'BUMP',date:row.date,result:row,officialResult:row.officialPerformance},'BUMP',row.date,[])?.cacheReview);
}

const testArtist='Test328';
p326.imported.songs[testArtist]=['A','B','C','D','E','F','G','H','A (Long version)','Title (正規副題)'].map(title=>({title}));
const src328=(host,songs)=>({url:'https://'+host+'.example/',songs,eligibleForOrderComparison:true});
assert.equal(p326.annotation328('A (Long version)',testArtist).title,'A (Long version)');
assert.equal(p326.annotation328('Title (正規副題)',testArtist).title,'Title (正規副題)');
assert.equal(p326.annotation328('B (架空の副題)',testArtist).title,'');
assert.equal(p326.annotation328('B (Long version).',testArtist).title,'B');
const seq328=['A','B','C','D','E','F','(EN)G','(EN)H'];
const duplicate328=p326.catalogueCompare305({sources:['a','b','c'].map(h=>src328(h,['A',...seq328]))},testArtist);
assert.equal(duplicate328.recommendation.songs.length,9);
const unsafe328=p326.catalogueCompare305({sources:[src328('a',['unknown',...seq328]),src328('b',seq328),src328('c',seq328)]},testArtist);
assert.ok(unsafe328.sources[0].registeredSongs.includes('unknown'));
const supported328=p326.catalogueCompare305({sources:[src328('a',['intro',...seq328]),src328('b',['intro(SE)',...seq328]),src328('c',seq328),src328('d',seq328.slice(0,6))]},testArtist);
assert.equal(supported328.recommendation.supportCount,3);
assert.equal(supported328.recommendation.encoreStartIndex,6);
assert.ok(supported328.sources[3].partialExtraction328);
assert.equal(supported328.sources[0].registeredSongs.length,8);
console.log('Annotation safety, registered repeats, inference and partial-list guard passed');
for(const row of records.filter(x=>x.artist==='BUMP'&&x.date==='2019-07-13')){
 expenses326[0].date=row.date;expenses326[1].date='2019-07-14';
 store326.set('liveLogExpenseGroups',JSON.stringify({g:{ids:['base-0','base-1'],shared:{artist:'BUMP',liveName:'',venue:'',prefecture:'',tour:1000,transport:2000,lodging:3000,note:'shared'}}}));
 const ctx=context326(),result=ctx.catalogueCompare305(row,'BUMP');
 const snapshot={artist:'BUMP',date:row.date,existingCount:1,targetId:'base-0',result,officialResult:row.officialPerformance};
 assert.match(ctx.commitSearchTransfer290(snapshot),/19曲/);
 const reloaded=context326();
 assert.equal(reloaded.rows[0].setlist,[...result.recommendation.songs.slice(0,17),'ENCORE',...result.recommendation.songs.slice(17)].join('\n'));
 assert.equal(reloaded.rows[0]._groupId,'g');assert.equal(reloaded.rows[0].ticket,8000);assert.equal(reloaded.rows[1].setlist,'other');
 assert.ok(!reloaded.rows[0].setlist.includes('aurora arc'));
 console.log('July grouped transfer and reload passed');
}
for(const row of records.filter(x=>x.artist==='BUMP'&&x.date==='2019-07-13')){
 const rec=p326.catalogueCompare305(row,'BUMP').recommendation;
 const slot=rec.songEvidence.slots[8];
 const added=row.sources.some(x=>x.url.includes('kerorin1010.com'));
 assert.equal(rec.fullOrderSupportCount,added?3:2);
 assert.equal(rec.encoreSupportCount,added?3:2);
 assert.equal(slot.supportCount,added?4:3);
 if(added){assert.ok(slot.unorderedHosts.includes('livefans.jp'));const lf=p326.catalogueCompare305(row,'BUMP').sources.find(x=>x.parseMethod==='livefans-detail');assert.equal(lf.registeredSongs.length,19);assert.equal(lf.eligibleForOrderComparison,false);assert.deepEqual(JSON.parse(JSON.stringify(rec.extraCandidates.map(x=>x.title))),['ダンデライオン']);}
 assert.equal(slot.alternatives.find(x=>x.title==='ダンデライオン').siteCount,1);
 assert.equal(slot.alternatives.find(x=>x.title==='真っ赤な空を見ただろうか').sites.filter(x=>x.refs.every(y=>y.partial)).length,1);
}
assert.equal(p326.registeredComparisonSongTitle('Makka na Sora wo Mita Darouka','BUMP'),'真っ赤な空を見ただろうか');
assert.equal(p326.registeredComparisonSongTitle('Makka na Sora wo Mita Darouka','乃木坂'),'');
console.log('Position evidence, partial-only corroboration and scoped transliteration passed');
assert.equal(p326.encoreAnnotation330('B (アンコール)',testArtist).title,'B');
p326.imported.songs[testArtist].push({title:'B (アンコール)'});
assert.equal(p326.encoreAnnotation330('B (アンコール)',testArtist),null);
assert.match(p326.exclusion330({title:'TOUR セトリ予想&考察'}),/予想記事/);
assert.match(p326.exclusion330({songs:['A (A) / B (B)','C (A) / D (B)']}),/複数パターン/);
const conflict330=src328('a',['A','B','C','D','F','E','(EN)G','(EN)H']);
const clean330=p326.catalogueCompare305({sources:[src328('a',seq328),conflict330,src328('b',seq328),src328('c',seq328)]},testArtist);
assert.equal(clean330.recommendation.supportCount,2);
assert.equal(clean330.recommendation.fullOrderSupportCount,2);
console.log('330: guarded encore suffix, preview exclusion and contradictory domain abstention passed');
for(const row of records.filter(x=>x.artist==='BUMP'&&x.date==='2019-09-22')){
 const r=p326.catalogueCompare305(row,'BUMP'),rec=r.recommendation;
 const reference=row.sources.find(x=>x.url.includes('fuk-iju.com')&&x.songs?.length).songs;
 assert.deepEqual(Array.from(rec.songs),reference.map(x=>x.replace(/^\(EN\)/,'')));
 assert.equal(rec.encoreStartIndex,reference.findIndex(x=>x.startsWith('(EN)')));
 assert.equal(rec.supportCount,3);
 assert.equal(rec.encoreSupportCount,3);
 assert.equal(r.sources.find(x=>x.url.includes('motoryokoblog.com')&&x.songs?.length).partialExtraction328,true);
 assert.ok(p326.cachedSnapshot327({artist:'BUMP',date:row.date,result:row,officialResult:row.officialPerformance},'BUMP',row.date,[])?.cacheReplay);
 console.log('September 22 saved replay:',rec.songs.length,rec.encoreStartIndex,rec.supportCount);
}
for(const row of records.filter(x=>x.artist==='BUMP'&&x.date==='2019-09-21')){
 const rec=p326.catalogueCompare305(row,'BUMP').recommendation;
 assert.equal(rec.songs.length,19);assert.equal(rec.encoreStartIndex,17);assert.equal(rec.supportCount,3);
}
for(const e of records.filter(x=>x.artist==='BUMP'&&x.date==='2019-11-04')){
 const proof=p326.tourEvidence332(e,records);
 const r=p326.catalogueCompare305({...e,tourSE332:proof},e.artist);
 console.log('November replay',proof,r.recommendation?.songs.length,r.recommendation?.supportCount,r.recommendation?.encoreStartIndex);
 assert.deepEqual(Array.from(r.recommendation.songs),e.sources.find(s=>s.url.includes('fuk-iju.com')&&s.songs?.length).songs.map(t=>t.replace(/^\(EN\)/,'')));
 assert.equal(r.recommendation.supportCount,3);
 assert.equal(r.recommendation.encoreStartIndex,17);
 assert.equal(p326.tourEvidence332({...e,artist:'Other'},records).length,0);
}
{
 const cases=['one','two','three'].map(h=>({...source326(h),pageTitle:'Example DAY2 夜公演',songs:['A','B','C','A','D','(EN)Finale']}));
 const test=(s,h='')=>p326.catalogueCompare305(p326.scope332({sources:s},h),'New sans catalogue').recommendation;
 assert.equal(test(cases,'DAY2').supportCount,3);
 assert.equal(test(cases,'夜公演').encoreStartIndex,5);
 assert.equal(test(cases,'昼公演'),null);
 assert.equal(test(cases.map(x=>({...x,pageTitle:'DAY20'})),'DAY2'),null);
 assert.equal(test(cases.map(x=>({...x,resolvedUrl:cases[0].url}))),null);
 assert.equal(test([cases[0],{...cases[1],songs:[...cases[1].songs].reverse()}]),null);
 assert.equal(test([]),null);
 console.log('332 unknown artist, repeated title, show scope, redirects and no evidence passed');
}
if(process.env.SMOKE332){
 const e=JSON.parse(require('node:fs').readFileSync(process.env.SMOKE332,'utf8')).searches[0];
 const ctx=context326();
 let event=e;
 if(e.artist==='乃木坂'&&process.env.CSV334){
  const parse=vm.runInContext('('+html.slice(html.indexOf('function parseSakamichiCsv('),html.indexOf('\n}',html.indexOf('function parseSakamichiCsv('))+2)+')',ctx);
  event=ctx.attachSchedule333(e,parse(require('node:fs').readFileSync(process.env.CSV334,'utf8')));
 }
 const r=ctx.catalogueCompare305(event,e.artist);
 if(process.env.RUN336){
  const rec=r.recommendation,en=rec?.encoreStartIndex;
  let saved=false;
  if(rec&&en!=null&&!rec.completenessWarning&&!rec.encoreConflict&&!rec.unmatchedSongs.length){
   const sample={artist:e.artist,date:e.date,result:r,officialResult:e.officialPerformance,existingCount:0};
   const feedback=ctx.commitSearchTransfer290(sample);
   const record=context326().rows.find(x=>x.artist===e.artist&&x.date===e.date);
   assert.equal(record.setlist,[...rec.songs.slice(0,en),'ENCORE',...rec.songs.slice(en)].join('\n'));
   saved=/転記完了/.test(feedback);
  }
  console.log('CHECK336',e.artist,e.date,rec?.songs.length,rec?.supportCount,en,saved,JSON.stringify(rec?.unmatchedSongs),!!e.officialPerformance?.liveName,!!e.officialPerformance?.officialLogoUrl);
  for(const x of r.sources.filter(x=>x.songs?.length))console.log('SRC336',e.date,x.url,x.parseMethod,x.registeredSongs.length,x.encoreStartIndex,x.eligibleForOrderComparison,JSON.stringify(x.unmatchedSongs.slice(0,4)),x.comparisonExclusion||'');
  if(rec)console.log('ORDER336',e.date,JSON.stringify(rec.songs));
 }
 console.log('CHECK334',e.date,event.sources.length-e.sources.length,r.recommendation?.unmatchedSongs,r.recommendation?.completenessWarning,r.recommendation?.encoreConflict);
 for(const hint of ['昼公演','夜公演'])console.log('SCOPE',e.date,hint,ctx.catalogueCompare305(ctx.scope332(e,hint),e.artist).recommendation?.songs?.length);
 console.log('RESULT compare',e.artist,r.recommendation?.songs.length,r.recommendation?.supportCount,r.recommendation?.encoreStartIndex);
 const items=r.sources.filter(x=>x.songs?.length);
 for(const x of items)console.log('DETAIL compare',x.excludedSongs,x.qualityStatus,x.registeredSongs?.length,x.encoreStartIndex,x.unmatchedSongs?.slice(0,6),x.dateScopeUnverified,x.sourceOriginHost);
 if(items.length>1&&items[0].registeredSongs&&items[1].registeredSongs) console.log('DETAIL diff',JSON.stringify(items[0].registeredSongs.map((t,i)=>[t,items[1].registeredSongs[i]]).filter(([a,b])=>a!==b).slice(0,8)));
}
{
 const a=source326('nova'), b=source326('star');
 a.songs[0]='『GO』(C:歌手)';
 b.songs[0]='GO';
 const r=p326.catalogueCompare305({sources:[a,b]},'BUMP');
 assert.equal(r.recommendation.songs.length,18);
 assert.equal(r.recommendation.songs[0],'GO');
 assert.equal(a.songs[0],'『GO』(C:歌手)');
 a.songs[0]='GO (別の曲)';
 assert.equal(p326.catalogueCompare305({sources:[a,b]},'BUMP').recommendation,null);
 console.log('333 metadata normalization, raw preservation and unknown suffix passed');
}
{
 const a=source326('theme-a',official), b=source326('theme-b',official), c=source326('theme-c',official);
 a.songs.unshift('Example Tourのテーマ');
 b.songs.splice(3,0,'Theme of Example Tour (SE)');
 const test=()=>p326.catalogueCompare305({sources:[a,b,c]},'BUMP').sources[0].registeredSongs;
 assert.equal(test().length,target.length);
 c.songs[2]='別の曲';
 assert.equal(test().length,target.length+1);
}
{
 const sources=['verified','numbered'].map((h,i)=>({...source326(h),parseMethod:i?'dated-song-table':'music-event-verified',songs:['A','B','C','D','アンコール','(EN)F']}));
 const compare=()=>p326.catalogueCompare305({sources},'No catalogue').recommendation;
 assert.equal(compare().encoreStartIndex,5);
 sources[0].parseMethod='unknown';
 assert.equal(compare(),null);
}
{
 const r={date:'2025-01-01',sources:[source326('original')]};
 const make=(liveid,starttime)=>['A','B','C','D','E','F'].map((title,i)=>({liveid,starttime,title,livedate:r.date,kyokume:i<4?i+1:i+97,kyokusu:i<4?4:2}));
 const day=make('a','12:00'),both=[...day,...make('b','18:30')];
 assert.equal(p326.attachSchedule333(r,day).sources[1].songs[4],'(EN)E');
 assert.equal(p326.attachSchedule333(r,day.slice(1)),r);
 assert.ok(p326.attachSchedule333(r,both).sources[0].dateScopeUnverified);
 assert.equal(p326.attachSchedule333(r,both,'18:30').sources.length,2);
 assert.equal(r.sources.length,1);
}

if(process.env.INDEX334){
 const db=JSON.parse(require('fs').readFileSync(process.env.INDEX334,'utf8'));
 for(const [artist,date,count,en] of [['乃木坂','2020-02-24',50,46],['BUMP','2017-09-16',18,16],['BUMP','2017-12-10',18,16],['BUMP','2019-07-13',19,17],['BUMP','2019-09-21',19,17],['BUMP','2019-09-22',20,17],['BUMP','2019-11-04',21,17]]){
  const row=db.searches.find(r=>r.artist===artist&&r.date===date);
  const ctx=context326(),snap=ctx.cachedSnapshot327({artist,date,result:row,officialResult:row.officialPerformance},artist,date,[]);
  assert.equal(snap?.result?.recommendation?.songs?.length,count,date);
  assert.equal(snap.result.recommendation.encoreStartIndex,en);
  if(artist==='乃木坂'){
   const original=store326.get('liveLogExpenseGroups');
   assert.match(ctx.commitSearchTransfer290(snap),/転記完了：50曲/);
   const stored=context326().rows.find(x=>x.artist===artist&&x.date===date);
   const titles=snap.result.recommendation.songs;
   assert.equal(stored.setlist,[...titles.slice(0,en),'ENCORE',...titles.slice(en)].join('\n'));
   assert.equal(store326.get('liveLogExpenseGroups'),original);
  }
 }
 console.log('334 seven compact replays passed');
}
{
 const ctx=context326();
 assert.equal(ctx.registeredComparisonSongTitle('バンドエイド剥がすような別れ方','乃木坂'),'バンドエイド剝がすような別れ方');
 const a=source326('annotation'),b=source326('plain');
 a.songs[0]='GO (C:歌手A + 歌手B) ※特別編成';
 const row=ctx.catalogueCompare305({sources:[a,b]},'BUMP').sources[0];
 assert.equal(row.registeredSongs[0],'GO');
 assert.ok(row.songs[0].includes('※'));
 a.songs[0]='GO ※別名';
 assert.notEqual(ctx.catalogueCompare305({sources:[a,b]},'BUMP').sources[0].registeredSongs[0],'GO');
}
if(process.env.REPLAY335){
 const ctx=context326(),parse=vm.runInContext('('+html.slice(html.indexOf('function parseSakamichiCsv('),html.indexOf('\n}',html.indexOf('function parseSakamichiCsv('))+2)+')',ctx);
 const csv=parse(require('fs').readFileSync('data/sakamichi-nsetlist.csv','utf8'));
 const expected={'2021-07-18':[28,24],'2021-11-20':[30,26],'2022-07-30':[26,23],'2022-07-31':[26,23],'2022-08-30':[33,30],'2022-08-31':[],'2023-04-02':[],'2023-05-27':[]};
 for(const [date,[count,boundary]] of Object.entries(expected)){
  const row=JSON.parse(require('fs').readFileSync('data/live-index334.json')).searches.find(x=>x.artist==='乃木坂'&&x.date===date);
  if(!row)continue;
  const e=ctx.attachSchedule333(row,csv),r=ctx.catalogueCompare305(e,row.artist),rec=r.recommendation;
  console.log('REPLAY335',date,rec?.songs.length,rec?.supportCount,rec?.encoreStartIndex,r.sources.filter(x=>x.partialExtraction328).length,r.sources.map(x=>x.unmatchedSongs?.slice(0,2)));
  if(process.env.REPLAY335==='verify'){
   // The live index is refreshed independently of this regression suite.
   // A newer disputed recommendation is allowed only if the repeat conflict still blocks transfer.
   if(date==='2022-08-31'&&rec){
    assert.ok(rec.completenessWarning||rec.encoreConflict,date);
    const matches=ctx.rows.filter(x=>x.artist===row.artist&&x.date===date);
    assert.throws(()=>ctx.commitSearchTransfer290({artist:row.artist,date,result:r,existingCount:matches.length,targetId:matches[0]?._id}),/追加曲|アンコール|比較/);
    continue;
   }
   assert.equal(rec?.songs.length,count,date);assert.equal(rec?.encoreStartIndex,boundary,date);
   if(count){assert.equal(rec.unmatchedSongs.length,0);assert.ok(!rec.completenessWarning&&!rec.encoreConflict)}
   if(count&&date.startsWith('2022')){
    const saved=ctx.cachedSnapshot327({artist:row.artist,date,result:e},row.artist,date,[]);
    const groups=store326.get('liveLogExpenseGroups');
    assert.ok(saved);assert.match(ctx.commitSearchTransfer290(saved),/転記完了/);
    const restored=context326().rows.find(x=>x.artist===row.artist&&x.date===date);
    assert.equal(restored.setlist,[...rec.songs.slice(0,boundary),'ENCORE',...rec.songs.slice(boundary)].join('\n'));
    assert.equal(store326.get('liveLogExpenseGroups'),groups);
   }
   if(date.startsWith('2022-08')&&row.sources.some(x=>x.songs.length===5))assert.ok(r.sources.some(x=>x.partialExtraction328));
  }
 }
}

{
 const repeated=p326.catalogueCompare305({sources:[source326('a'),source326('b'),source326('c',official,16,[target[0]])]},'BUMP');
 assert.ok(repeated.recommendation?.completenessWarning);
 const prefix={sources:[],recommendation:{songs:['A','B','C'],encoreStartIndex:2}};
 assert.match(env.compareStatus336([...prefix.sources,{partialExtraction328:true,registeredSongs:['A','B']}],prefix.recommendation),/部分資料も取得範囲で一致/);
 assert.match(env.compareStatus336([...prefix.sources,{partialExtraction328:true,registeredSongs:['A','Z']}],prefix.recommendation),/部分資料に相違/);
 const picture=vm.runInNewContext('('+html.slice(html.indexOf('function officialPicture336'),html.indexOf('async function officialMedia336'))+')',{URL});
 const page='https://www.nogizaka46.com/s/n46/live/L123';
 const title='乃木坂46 星の旅2026';
 const find=(alt,url)=>picture({images:[[alt,url]]},page,title);
 assert.equal(find(title,'/tour/logo.png').officialLogoUrl,'https://www.nogizaka46.com/tour/logo.png');
 assert.ok(find(title+' キービジュアル','/tour/visual.webp').visual336);
 for(const src of ['/common/logo.png','/OGP.jpg','https://notnogizaka46.com/logo.png','http://www.nogizaka46.com/logo.png'])assert.ok(!find(title+'ロゴ',src).officialLogoUrl);
 assert.ok(!find('乃木坂46','/tour/logo.png').officialLogoUrl);
 console.log('336 repeat hold, partial agreement and event-specific logo passed');
}
{
 const s=['裸足でSummer','日常','ごめんね、スムージー','羽根の記憶','空扉','制服のマネキン','(EN)ハウス！'];
 const pages=[s,[...s.slice(0,2),'ごめんね','スムージー',...s.slice(3)]].map((songs,i)=>({songs,eligibleForOrderComparison:true,url:'https://site'+i+'.example/'}));
 const result=p326.catalogueCompare305({sources:pages},'乃木坂');
 assert.equal(result.recommendation?.encoreStartIndex,6);
 assert.equal(result.sources[1].registeredSongs[2],'ごめんね、スムージー');
 assert.equal(p326.catalogueCompare305({sources:pages.slice(1)},'乃木坂').sources[0].registeredSongs.length,8);
}
if(process.env.SAVE_RECHECK336){
 for(const entry of JSON.parse(require('fs').readFileSync(process.env.SAVE_RECHECK336,'utf8'))){
  const ctx=context326(),songs=entry.songs,artist=entry.a,date=entry.d;
  // Only exercise persistence of a previously compared result, not voting or discovery.
  const rec={songs,encoreStartIndex:entry.b,supportCount:entry.s};
  const message=ctx.commitSearchTransfer290({artist,date,result:{recommendation:rec},existingCount:0});
  const stored=context326().rows.find(x=>x.artist===artist&&x.date===date);
  assert.equal(stored.setlist,[...songs.slice(0,entry.b),'ENCORE',...songs.slice(entry.b)].join('\n'));
  console.log('SAVED336',date,message);
 }
}
