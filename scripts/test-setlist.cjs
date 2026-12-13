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
