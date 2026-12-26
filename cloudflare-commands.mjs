const aliases = new Map(Object.entries({
  'news nikalo': '/scan', 'scan karo': '/scan', 'khabrein dikhao': '/scan',
  'kya haal': '/start', 'haal bata': '/start', madad: '/help',
}));
export function classify(text, botName = '') {
  const value = text.trim().toLowerCase().replace(/\s+/g, ' ');
  if (!value) return null;
  if (aliases.has(value)) return aliases.get(value);
  const match = /^\/(start|help|scan)(?:@([a-z0-9_]+))?(?: |$)/.exec(value);
  if (match && (!match[2] || match[2] === botName.toLowerCase())) return '/' + match[1];
  return value.startsWith('/') ? '/unknown' : 'casual';
}
export async function makeReply(text, { scan, casual, botName }) {
  switch (classify(text, botName)) {
    case '/start': return 'Salaam! Main Wise bot hoon. News ke liye /scan, commands ke liye /help.';
    case '/help': return '/start — intro; /scan — news; /help — madad. Ya Hinglish mein seedha message bhejo.';
    case '/scan': return await scan() || 'Abhi koi news report taiyar nahi hai. Thodi der baad try karo.';
    case 'casual': return await casual(text.trim()) || 'Abhi reply nahi de pa raha. Thodi der baad try karo.';
    case '/unknown': return 'Ye command nahi pehchani. /help dekho.';
    default: return null;
  }
}
