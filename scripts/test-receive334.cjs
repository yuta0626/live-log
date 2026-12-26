const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const page=fs.readFileSync('index.html','utf8'),code=page.slice(page.indexOf('async function fetchSetoliAndTransfer(additional=false)'),page.indexOf('const workflowOrigin='));
const data=new Map(),artist='BUMP',date='2018-01-01',id='abcdefghij12348abcd',key='liveLogPending334:'+artist+'|'+date;
let now=100,dispatch=0,reads=0,shown=0,mode='offline';
const status={append(){}},controls={setoliStatus:status,setoliArtist:{value:artist},setoliDate:{value:date},setoliTransferBtn:{}};
async function click(){
 const c=vm.createContext({URL,document:{getElementById:k=>controls[k],createElement:()=>({})},sessionStorage:{getItem:()=>null},localStorage:{getItem:k=>data.get(k),setItem:(k,v)=>data.set(k,v),removeItem:k=>data.delete(k)},workflowOrigin:'host',workflowConnected:()=>true,resolveLivelogArtist:x=>x,crypto:{randomUUID:()=>id},Date:{now:()=>now},setTimeout:(f,n)=>{now+=n;f()},clearTimeout(){},AbortSignal,allExpenses:[],normalizeDate:x=>x,cachedSnapshot327:()=>null,
 fetch:async url=>({ok:true,json:async()=>({workflow_runs:[{display_title:'LIVE LOG '+id,status:mode==='queued'?'queued':'completed',conclusion:mode==='failed'?'failure':'success'}]})}),
 workflowRequest:async(h,path)=>{
 if(path==='/dispatch'){dispatch++;return {ok:true}}
 reads++;if(mode==='temporary'){mode='ok';throw new TypeError('offline')}
 if(mode==='offline')throw Error('offline');
 return {ok:true,json:async()=>({searches:[{artist,date,requestId:'old'}, {artist,date,requestId:id,discoveryStats:{}}]})}},
 tourEvidence332:()=>[],scope332:x=>{assert.equal(x.requestId,id);return x},catalogueCompare305:()=>({}),prepareComparison326:()=>({}),showSavedSearchResult:()=>shown++});
 vm.runInContext(code,c);await c.fetchSetoliAndTransfer(true);
}
(async()=>{
 await click();assert.ok(data.has(key));mode='queued';await click();assert.equal(reads,1);assert.match(status.textContent,/中断/);
 mode='ok';await click();assert.equal(shown,1,status.textContent);assert.equal(dispatch,1);assert.ok(!data.has(key));
 mode='failed';await click();assert.match(status.textContent,/failure/);assert.ok(!data.has(key));assert.equal(shown,1);
 mode='temporary';await click();assert.equal(shown,2,status.textContent);assert.equal(dispatch,3);assert.ok(!data.has(key));
 console.log('335 interruption, queue, delayed response, old ID, reload, failure passed');
})().catch(e=>{console.error(e);process.exitCode=1});
