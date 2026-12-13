const origin = 'https://yuta0626.github.io';
const redirect = origin + '/live-log/github-login.html';
const api = 'https://api.github.com';
const repo = api + '/repos/yuta0626/live-log';
const encoder = new TextEncoder();
const headers = {'Access-Control-Allow-Origin':origin,'Access-Control-Allow-Headers':'Content-Type',
 'Access-Control-Allow-Methods':'POST, OPTIONS','Cache-Control':'no-store'};
const reply = (body,status=200) => Response.json(body,{status,headers});
const github = token => ({Authorization:'Bearer '+token,'User-Agent':'live-log','Accept':'application/vnd.github+json'});

async function exchange(env,params) {
 const response = await fetch('https://github.com/login/oauth/access_token',{
  method:'POST',headers:{Accept:'application/json','Content-Type':'application/json'},
  body:JSON.stringify({client_id:env.CLIENT_ID,client_secret:env.CLIENT_SECRET,...params})
 });
 if(!response.ok) throw Error();
 const t = await response.json();
 if(!t.access_token || !t.refresh_token || !t.expires_in) return null;
 const user = await fetch(api+'/user',{headers:github(t.access_token)});
 if(!user.ok || (await user.json()).id !== 304433950) return null;
 return {access:t.access_token,refresh:t.refresh_token,expires:Date.now()+1000*t.expires_in};
}

async function key(env) {
 const digest = await crypto.subtle.digest('SHA-256',encoder.encode('live-log/session/v1/'+env.CLIENT_SECRET));
 return crypto.subtle.importKey('raw',digest,'AES-GCM',false,['encrypt','decrypt']);
}
async function seal(env,session) {
 const iv=crypto.getRandomValues(new Uint8Array(12));
 const data=await crypto.subtle.encrypt({name:'AES-GCM',iv},await key(env),encoder.encode(JSON.stringify(session)));
 return btoa(String.fromCharCode(...iv,...new Uint8Array(data)));
}
async function openSession(env,value) {
 const bytes=Uint8Array.from(atob(value),c=>c.charCodeAt(0));
 const data=await crypto.subtle.decrypt({name:'AES-GCM',iv:bytes.slice(0,12)},await key(env),bytes.slice(12));
 return JSON.parse(new TextDecoder().decode(data));
}

export default {
 async fetch(request,env) {
  if(request.headers.get('Origin')!==origin) return reply({},403);
  if(request.method==='OPTIONS') return new Response(null,{headers});
  if(request.method!=='POST'||request.headers.get('Content-Type')!=='application/json') return reply({},400);
  if(!env.CLIENT_SECRET || !env.CLIENT_ID) return reply({},503);
  try {
   const body=await request.json();
   const path=new URL(request.url).pathname;
   if(path==='/config') return reply({client:env.CLIENT_ID});
   if(path==='/login'){
    if(!body.code || !/^[a-f0-9]{64}$/.test(body.verifier)) return reply({},400);
    const session=await exchange(env,{code:body.code,code_verifier:body.verifier,redirect_uri:redirect});
    return session ? reply({session:await seal(env,session)}) : reply({},401);
   }
   const session=await openSession(env,body.session).catch(()=>null);
   if(!session) return reply({},401);
   if(session.expires<Date.now()+60000){
    const fresh=await exchange(env,{grant_type:'refresh_token',refresh_token:session.refresh});
    return fresh ? reply({renewed:await seal(env,fresh)}) : reply({},401);
   }
   const auth=github(session.access);
   if(path==='/dispatch'){
    const {artist,date,request_id}=body;
    if(typeof artist!=='string'||!artist.trim()||artist.length>150||!/^\d{4}-\d{2}-\d{2}$/.test(date)||
       !Number.isFinite(Date.parse(date))||new Date(date).toISOString().slice(0,10)!==date||
       !/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/.test(request_id)) return reply({},400);
    const r=await fetch(repo+'/actions/workflows/discover-setlists.yml/dispatches',{
     method:'POST',headers:{...auth,'Content-Type':'application/json'},
     body:JSON.stringify({ref:'main',inputs:{artist,date,request_id}})});
    return reply({},r.ok?200:r.status);
   }
   if(path==='/result'){
    const r=await fetch(repo+'/contents/data/setlist-search-candidates.json?ref=main&t='+Date.now(),
     {headers:{...auth,Accept:'application/vnd.github.raw+json'}});
    return r.ok ? new Response(r.body,{headers:{...headers,'Content-Type':'application/json'}}) : reply({},r.status);
   }
   return reply({},404);
  } catch {return reply({},502);}
 }
};
