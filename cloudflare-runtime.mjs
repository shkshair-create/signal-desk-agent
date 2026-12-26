import agent, { discover, processUpdate } from './cloudflare-agent.mjs';
import skills from './SKILLS.md';
export const SCAN_CRON = '17 2 * * *';
export const WATCH_CRON = '*/15 * * * *';
const feeds = ['https://feeds.bbci.co.uk/news/science_and_environment/rss.xml','https://feeds.bbci.co.uk/news/technology/rss.xml','https://www.thehindu.com/sci-tech/science/feeder/default.rss'];
const put = (db,name,value) => db.prepare('INSERT INTO agent_state(name,value,updated_at) VALUES(?,?,?) ON CONFLICT(name) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at').bind(name,value,Date.now()).run();
export function parseItems(xml, now) {
  return Array.from(xml.matchAll(/<item(?:\s[^>]*)?>([\s\S]*?)<\/item>/gi)).slice(0,18).flatMap(([,item])=>{
    const field = name => (item.match(new RegExp('<'+name+'>([\\s\\S]*?)</'+name+'>','i'))?.[1]||'').trim().replace(/^<!\[CDATA\[|\]\]>$/g,'');
    const title=field('title'), link=field('link'), time=Date.parse(field('pubDate'));
    if (!title || !Number.isFinite(time) || time>now || now-time>259200000 || !/^https:\/\/(?:www\.)?(?:bbc\.(?:co\.uk|com)|thehindu\.com)\//.test(link) || /\b(kill|murder|gore|rape|porn|casino|gambling|alcohol|betting|death)\b/i.test(title)) return [];
    return [{title:title.slice(0,220),link:link.slice(0,500),time}];
  });
}
async function boundedText(response) {
  const reader=response.body?.getReader(); if (!reader) return '';
  const decoder=new TextDecoder(); let size=0, text='';
  while(true) { const {done,value}=await reader.read(); if (done) return text+decoder.decode(); size+=value.length; if(size>262144){await reader.cancel(); return '';} text+=decoder.decode(value,{stream:true}); }
}
export async function scheduledRun(cron, env, io=fetch, now=Date.now()) {
  if (!env.DB) throw new Error('D1 binding required');
  if (cron===SCAN_CRON) {
    const items=new Map(); let ok=0;
    for (let i=0;i<feeds.length;i++) {
      try {
        const r=await io(feeds[i],{signal:AbortSignal.timeout(3500)});
        if(r.ok){ for(const item of parseItems(await boundedText(r),now)) items.set(item.link,item); ok++; }
      } catch { /* other feeds can succeed */ }
      await put(env.DB,'scan:progress',JSON.stringify({time:now,attempted:i+1,ok}));
    }
    const top=[...items.values()].sort((a,b)=>b.time-a.time).slice(0,8);
    if(top.length) await put(env.DB,'scan:latest',top.map(x=>x.title+'\n'+x.link).join('\n\n').slice(0,4000));
  } else if (cron===WATCH_CRON) {
    let eligible=[], status='ok';
    try { eligible=await discover(env,io); if(!eligible.length) status='no-free-route'; } catch { status='catalog-error'; }
    await put(env.DB,'watchdog:progress',JSON.stringify({time:now,eligible,status}));
    const batch=await env.DB.prepare("SELECT update_id FROM telegram_inbox WHERE status='pending' ORDER BY received_at LIMIT 2").all();
    for(const row of batch.results) await processUpdate(row.update_id,env,io).catch(()=>{});
  }
}
export default {
  fetch(request,env,ctx) {
    if(new URL(request.url).pathname==='/health' && request.method==='GET') return Response.json({status:'draft',skillsBundled:skills.trim().length>0});
    return agent.fetch(request,env,ctx);
  },
  scheduled(event,env,ctx) {ctx.waitUntil(scheduledRun(event.cron,env));}
};
