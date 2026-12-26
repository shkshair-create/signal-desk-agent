import ingress from './cloudflare-worker-draft.mjs';
import { makeReply } from './cloudflare-commands.mjs';
const models = ['z-ai/glm-5.3:free','google/gemma-4-26b-a4b-it:free','google/gemma-4-31b-it:free'];
const openrouter = 'https://openrouter.ai/api/v1';
const get = (db, name) => db.prepare('SELECT value FROM agent_state WHERE name=?').bind(name).first('value');
const put = (db, name, value) => db.prepare('INSERT INTO agent_state(name,value,updated_at) VALUES(?,?,?) ON CONFLICT(name) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at').bind(name, value, Date.now()).run();
export function freeModels(catalog) {
  return models.filter(id => (catalog?.data || []).some(row => row.id === id && row.pricing && ['prompt','completion'].every(k => ['0',0].includes(row.pricing[k])) && Object.values(row.pricing).every(v => v === 0 || v === '0')));
}
export async function discover(env, io = fetch) {
  if (!env.OPENROUTER_API_KEY) return [];
  const res = await io(openrouter+'/models', {signal: AbortSignal.timeout(3500)});
  if (!res.ok) return [];
  return freeModels(await res.json());
}
export async function casual(env, text, io = fetch) {
  let allowed;
  try { allowed = await discover(env, io); } catch { return null; }
  for (const model of allowed) {
    try {
      const response = await io(openrouter+'/chat/completions', {
        method: 'POST', signal: AbortSignal.timeout(4500),
        headers: {'content-type':'application/json', authorization:'Bearer '+env.OPENROUTER_API_KEY},
        body: JSON.stringify({model, max_tokens:180, provider:{allow_fallbacks:false, max_price:{prompt:0,completion:0}}, messages:[{role:'system',content:'Reply briefly in Roman Urdu or Hinglish. No tools or live news.'},{role:'user',content:text.slice(0,2000)}]})
      });
      if (response.status === 402) { await put(env.DB,'watchdog:last_billing_block', model); return null; }
      if (!response.ok) continue;
      const result = await response.json();
      if (Number(result.usage?.cost || 0) > 0 || result.error) return null;
      const answer = result.choices?.[0]?.message?.content;
      if (typeof answer === 'string' && answer.trim()) return answer.trim();
    } catch { /* try the next eligible free model */ }
  }
  return null;
}
export async function processUpdate(id, env, io = fetch) {
  if (!env.TELEGRAM_BOT_TOKEN) return;
  const claimed = await env.DB.prepare("UPDATE telegram_inbox SET status='processing', attempts=attempts+1 WHERE update_id=? AND status='pending' RETURNING chat_id, body").bind(id).first();
  if (!claimed) return;
  let status = 'failed';
  try {
    const reply = await makeReply(claimed.body,{botName:env.TELEGRAM_BOT_NAME,scan:()=>get(env.DB,'scan:latest'), casual:text=>casual(env,text,io)});
    if (!reply) { status = 'sent'; return; }
    const response = await io('https://api.telegram.org/bot'+env.TELEGRAM_BOT_TOKEN+'/sendMessage', {
      method:'POST', signal:AbortSignal.timeout(5000), headers:{'content-type':'application/json'},
      body:JSON.stringify({chat_id:claimed.chat_id,text:reply.slice(0,4000)})
    });
    if (response.ok && (await response.json()).ok === true) status = 'sent';
  } finally {
    // Never automatically replay an ambiguous send: Telegram has no idempotency key for sendMessage.
    await env.DB.prepare('UPDATE telegram_inbox SET status=? WHERE update_id=?').bind(status,id).run();
  }
}
export default {
  async fetch(request,env,ctx) {
    const path = new URL(request.url).pathname;
    if (path === '/health' && request.method === 'GET') return Response.json({status:'draft',replyConfigured:!!(env.DB && env.TELEGRAM_BOT_TOKEN && env.WEBHOOK_SECRET && env.TELEGRAM_CHAT_ID)});
    const copy = path === '/telegram' && request.method === 'POST' ? request.clone() : null;
    const response = await ingress.fetch(request,env);
    if (copy && response.status === 204) {
      const update = await copy.json();
      if (update.message?.chat?.type === 'private' && String(update.message.chat.id) === env.TELEGRAM_CHAT_ID && typeof update.message.text === 'string') {
        ctx.waitUntil(processUpdate(update.update_id,env).catch(()=>{}));
      }
    }
    return response;
  }
};
