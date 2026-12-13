import assert from 'node:assert/strict';
import worker from '../worker/setlist.mjs';
const origin='https://yuta0626.github.io';
const env={CLIENT_ID:'test',CLIENT_SECRET:'unit-test'};
const post=(path,body,source=origin)=>worker.fetch(new Request('https://worker.invalid/'+path,{
 method:'POST',headers:{Origin:source,'Content-Type':'application/json'},body:JSON.stringify(body)
}),env);
let owner=false,starts=0;
const inputs={artist:'BUMP',date:'2024-02-29',request_id:crypto.randomUUID()};
global.fetch=async(url,options)=>{
 if(url.endsWith('/access_token'))return Response.json({access_token:'test-access',refresh_token:'test-refresh',expires_in:JSON.parse(options.body).refresh_token?3600:10});
 if(url.endsWith('/user'))return Response.json({id:owner?304433950:1});
 assert.equal(options.headers.Authorization,'Bearer test-access');
 if(url.includes('/contents/'))return Response.json({searches:[]});
 assert.equal(url,'https://api.github.com/repos/yuta0626/live-log/actions/workflows/discover-setlists.yml/dispatches');
 assert.deepEqual(JSON.parse(options.body),{ref:'main',inputs});
 starts++;
 return new Response(null,{status:204});
};
const login={code:'test',verifier:'a'.repeat(64)};
assert.equal((await post('login',login,'https://invalid.example')).status,403);
assert.equal((await post('login',login)).status,401);
owner=true;
const {session}=await (await post('login',login)).json();
assert.ok(session&&!session.includes('test-access'));
assert.equal((await post('dispatch',{session:'!'+session})).status,401);
const {renewed}=await (await post('dispatch',{session,...inputs})).json();
assert.ok(renewed&&renewed!==session);
assert.equal(starts,0);
assert.equal((await post('dispatch',{session:renewed,...inputs,date:'2023-02-29'})).status,400);
assert.equal((await post('dispatch',{session:renewed,...inputs,ref:'other'})).status,200);
assert.equal(starts,1);
assert.deepEqual(await (await post('result',{session:renewed})).json(),{searches:[]});
console.log('Worker tests passed');
