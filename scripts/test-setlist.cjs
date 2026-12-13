const assert=require('node:assert/strict');
const html=require('node:fs').readFileSync('index.html','utf8');
const code=html.slice(html.indexOf('function commitSearchTransfer290('),html.indexOf('function showSavedSearchResult('));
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
const policy=html.slice(html.indexOf(' const hasNogizakaEvidence='),html.indexOf(' const saveExcluded='));
const display=new Function('policyReady','approved','preferred','metadata','isExcluded','confirmed',policy+';return canDisplay');
const photo=ready=>display(ready,new Set(['old','blocked','other','unknown','cover','shared','festival','https://www.nogizaka46.com/files/a.jpg','https://nogizaka46.com.invalid/a.jpg']),new Set(['new']),new Map([['old',{title:'乃木坂46 ライブ'}],['new',{title:'乃木坂４６ メンバーの休日'}],['blocked',{title:'乃木坂46'}],['other',{title:'日向坂46'}],['cover',{title:'乃木坂46の曲を歌うAKB48'}],['shared',{title:'乃木坂46と櫻坂46'}],['festival',{title:'乃木坂46、イコラブなど豪華４組集合'}]]),u=>u==='blocked',new Set());
assert.ok(photo(true)('old')&&photo(true)('new'));
for(const url of ['blocked','other','unreviewed','unknown','cover','shared','festival','https://nogizaka46.com.invalid/a.jpg'])assert.equal(photo(true)(url),false);
assert.ok(photo(true)('https://www.nogizaka46.com/files/a.jpg'));
assert.equal(photo(false)('old'),false);
console.log('Cross-artist comparison and photo policy passed');

const merge=html.slice(html.indexOf('  for(const u of feedback.urls)'),html.indexOf('  policyReady=true;'));
const decide=new Function('feedback','review','approved','autoExcluded','reviewReasons','metadata',merge+';return [...approved].filter(u=>!autoExcluded.has(u))');
const simulate=enabled=>decide({preferred:['manual'],urls:['removed']},
 {preferenceGate:enabled,autoApproved:['auto','removed','pending','rejected','blog'],pending:[{src:'pending'}],candidates:[{src:'rejected',autoExclude:true}]},
 new Set(),new Set(),new Map(),new Map(['auto','removed','pending','rejected'].map(u=>[u,{title:'乃木坂46 ブログ'}])));
assert.deepEqual(simulate(true),['manual','auto','blog']);
assert.deepEqual(simulate(false),['manual']);

const checkHeld=new Function('policyReady','approved','preferred','metadata','isExcluded','confirmed','confirm','localStorage','draw','selected','excluded','preferredKey','confirmedKey',policy+';return {adoptPhoto,canDisplay,needsConfirmation,feedbackData}');
const removed=new Set(), store=new Map();
let accept=false;
const heldUI=checkHeld(true,new Set(),new Set(),new Map(),u=>removed.has(u),new Set(),()=>accept,
 {setItem:(k,v)=>store.set(k,v)},()=>{},new Set(),removed,'liked','confirmed');
assert.ok(heldUI.needsConfirmation('untitled'));
heldUI.adoptPhoto('untitled',{naturalWidth:640});
assert.equal(heldUI.canDisplay('untitled'),false);
accept=true;
heldUI.adoptPhoto('untitled',{naturalWidth:0});
assert.equal(store.size,0);
heldUI.adoptPhoto('untitled',{naturalWidth:640});
assert.ok(heldUI.canDisplay('untitled'));
assert.equal(heldUI.needsConfirmation('untitled'),false);
assert.deepEqual(heldUI.feedbackData().confirmedNogizaka,['untitled']);
removed.add('untitled');
assert.equal(heldUI.canDisplay('untitled'),false);
assert.deepEqual(heldUI.feedbackData().preferred,[]);
assert.deepEqual(heldUI.feedbackData().confirmedNogizaka,[]);
console.log('Confirmed photo adoption, cancellation and exclusion passed');
