import assert from 'node:assert/strict';
import { readFile, writeFile, unlink } from 'node:fs/promises';
import agent, { freeModels, casual, processUpdate } from './cloudflare-agent.mjs';
const models=['z-ai/glm-5.3:free','google/gemma-4-26b-a4b-it:free'];
const eligible=models.map(id=>({id,pricing:{prompt:'0',completion:'0'}}));
assert.deepEqual(freeModels({data:[...eligible,{id:'google/gemma-4-31b-it:free',pricing:{prompt:'0',completion:'0.01'}}]}),models);
assert.deepEqual(freeModels({data:[{id:models[0],pricing:{prompt:'0'}}]}),[]);
const state=new Map(), inbox=new Map();
const DB={prepare(sql){return {bind(...a){return {
  first(){if(sql.startsWith('SELECT value'))return state.get(a[0]);const r=inbox.get(a[0]);if(r?.status==='pending'){r.status='processing';return r;}},
  run(){if(sql.startsWith('INSERT INTO agent_state'))state.set(a[0],a[1]);else if(sql.startsWith('INSERT INTO telegram_inbox')&&!inbox.has(a[0]))inbox.set(a[0],{chat_id:a[1],body:a[2],status:'pending'});else if(sql.startsWith('UPDATE'))inbox.get(a[1]).status=a[0];},
};},all(){return {results:[...inbox].filter(([,r])=>r.status==='pending').slice(0,2).map(([update_id])=>({update_id}))};}};}};
const env={DB,WEBHOOK_SECRET:'mock-only',TELEGRAM_CHAT_ID:'7',TELEGRAM_BOT_TOKEN:'mock-only',OPENROUTER_API_KEY:'mock-only'};
const calls=[];
const mock=async (url,opts)=>{calls.push(url); if(url.endsWith('/models'))return Response.json({data:eligible});if(url.endsWith('/sendMessage')){assert.match(JSON.parse(opts.body).text,/Wise bot/);return Response.json({ok:true});}const payload=JSON.parse(opts.body);assert.equal(payload.provider.max_price.prompt,0);if(payload.model===models[0])return new Response('',{status:429});return Response.json({choices:[{message:{content:'mock Hinglish'}}]});};
assert.equal(await casual(env,'hello',mock),'mock Hinglish');
assert.equal(await casual(env,'hello',async u=>u.endsWith('/models')?Response.json({data:eligible}):new Response('',{status:402})),null);
assert.equal(state.get('watchdog:last_billing_block'),models[0]);
const jobs=[]; const old=globalThis.fetch; globalThis.fetch=mock;
try {
  const req=token=>new Request('https://worker.invalid/telegram',{method:'POST',headers:{'X-Telegram-Bot-Api-Secret-Token':token},body:JSON.stringify({update_id:2,message:{chat:{type:'private',id:7},text:'kya haal'}})});
  const ctx={waitUntil(p){jobs.push(p);}};
  assert.equal((await agent.fetch(req('bad'),env,ctx)).status,403);
  assert.equal((await agent.fetch(req('mock-only'),env,ctx)).status,204);
  assert.equal((await agent.fetch(req('mock-only'),env,ctx)).status,204);
  await Promise.all(jobs);
  assert.equal(calls.filter(u=>u.endsWith('/sendMessage')).length,1);
  assert.equal(inbox.get(2).status,'sent');
  await processUpdate(2,env,mock);
} finally {globalThis.fetch=old;}
const tmp=new URL('./cloudflare-runtime.test-temp.mjs',import.meta.url);
await writeFile(tmp,(await readFile(new URL('./cloudflare-runtime.mjs',import.meta.url),'utf8')).replace("import skills from './SKILLS.md';",'const skills='+JSON.stringify(await readFile(new URL('./SKILLS.md',import.meta.url),'utf8'))+';'));
try {
  const {scheduledRun,SCAN_CRON,WATCH_CRON,default:runtime}=await import(tmp.href);
  const now=Date.parse('2026-12-26T02:17:00Z');
  let feeds=0;
  await scheduledRun(SCAN_CRON,env,async()=>{feeds++;return new Response('<rss><item><title>Science mock</title><link>https://www.bbc.com/science/example</link><pubDate>Sat, 26 Dec 2026 01:00:00 GMT</pubDate></item></rss>');},now);
  assert.equal(feeds,3);
  assert.match(state.get('scan:latest'),/Science mock/);
  await scheduledRun(WATCH_CRON,env,mock,now);
  assert.deepEqual(JSON.parse(state.get('watchdog:progress')).eligible,models);
  assert.equal((await (await runtime.fetch(new Request('https://worker.invalid/health'),env,{})).json()).skillsBundled,true);
} finally {await unlink(tmp);}
