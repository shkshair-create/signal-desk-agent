// Draft ingress only. Do not attach the production webhook yet.
// Bind DB and set WEBHOOK_SECRET and TELEGRAM_CHAT_ID before staging.
// CREATE TABLE telegram_inbox (update_id INTEGER PRIMARY KEY, chat_id TEXT NOT NULL, body TEXT NOT NULL, received_at INTEGER NOT NULL);
export default {
  async fetch(request, env) {
    const path = new URL(request.url).pathname;
    if (path === '/health' && request.method === 'GET') {
      return Response.json({ status: 'draft', telegramReplies: false });
    }
    if (path !== '/telegram' || request.method !== 'POST') return new Response(null, { status: 404 });
    if (!env.WEBHOOK_SECRET || !env.TELEGRAM_CHAT_ID || !env.DB) return new Response(null, { status: 503 });
    if (request.headers.get('X-Telegram-Bot-Api-Secret-Token') !== env.WEBHOOK_SECRET) return new Response(null, { status: 403 });
    let update;
    try { update = await request.json(); } catch { return new Response(null, { status: 400 }); }
    if (!Number.isSafeInteger(update?.update_id)) return new Response(null, { status: 400 });
    const message = update.message;
    if (message?.chat?.type !== 'private' || String(message.chat.id) !== env.TELEGRAM_CHAT_ID || typeof message.text !== 'string') return new Response(null, { status: 204 });
    try {
      await env.DB.prepare('INSERT INTO telegram_inbox (update_id, chat_id, body, received_at) VALUES (?, ?, ?, ?) ON CONFLICT(update_id) DO NOTHING')
        .bind(update.update_id, env.TELEGRAM_CHAT_ID, message.text, Date.now()).run();
    } catch { return new Response(null, { status: 503 }); }
    return new Response(null, { status: 204 });
  }
};
