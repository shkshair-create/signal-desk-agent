"""Fail-closed free-only routing and bounded discovery. No SDK or paid fallback."""
import datetime
import html
import json
import pathlib
import re
import urllib.error
from decimal import Decimal, InvalidOperation

CATALOGS = {
 'OpenRouter': 'https://openrouter.ai/api/v1/models',
 'Groq': 'https://api.groq.com/openai/v1/models',
 'Gemini': 'https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000',
}
DOCS = {
 'Groq': 'https://console.groq.com/docs/rate-limits',
 'Gemini': 'https://aistudio.google.com/docs/pricing.md',
 'Cloudflare': 'https://developers.cloudflare.com/workers-ai/platform/pricing/',
}
ENDPOINTS = {
 'OpenRouter': 'https://openrouter.ai/api/v1/chat/completions',
 'Groq': 'https://api.groq.com/openai/v1/chat/completions',
 'Gemini': 'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions',
 'NVIDIA': 'https://integrate.api.nvidia.com/v1/chat/completions',
 'Cohere': 'https://api.cohere.ai/compatibility/v1/chat/completions',
}
KEYS = {'OpenRouter':'OPENROUTER_API_KEY','Groq':'GROQ_API_KEY','Gemini':'GEMINI_API_KEY',
        'Cloudflare':'CLOUDFLARE_API_TOKEN','NVIDIA':'NVIDIA_API_KEY','Cohere':'COHERE_API_KEY'}
FLAGS = {'OpenRouter':'OPENROUTER_FREE_ONLY','Groq':'GROQ_FREE_ONLY','Gemini':'GEMINI_FREE_ONLY',
         'Cloudflare':'CLOUDFLARE_FREE_ONLY','NVIDIA':'NVIDIA_TRIAL_ONLY','Cohere':'COHERE_TRIAL_ONLY'}

class SkipRoute(Exception):
 pass

def zero_price(item):
 try:
  p=item['pricing']
  return all(Decimal(str(p[k])) == 0 for k in ('prompt','completion')) and all(Decimal(str(v))==0 for v in p.values())
 except (KeyError,TypeError,ValueError,InvalidOperation):
  return False

def billing_failure(code, message):
 text=str(message).lower()
 return code==402 or bool(re.search(r'payment.?required|billing|insufficient.?credit|credit.?balance|out.of.credits|paid.?quota|quota.*(?:paid|payment|upgrade)|(?:upgrade|payment).*quota',text))

def clean_id(value):
 return isinstance(value,str) and bool(re.fullmatch(r'[A-Za-z0-9@_~./:+-]{1,180}',value))

class Watchdog:
 def __init__(self, env, api, read_text, root='.', notice=None):
  self.env=env; self.api=api; self.read_text=read_text; self.root=pathlib.Path(root)
  self.notice=notice; self.blocked=set(); self.cache={}; self.notified=set()
  self.state=self.load('free-only-state.json', {'disabled':{},'discovered':[]})
  self.state.setdefault('disabled',{}); self.state.setdefault('discovered',[])
 def load(self,name,default):
  try:return json.loads((self.root/name).read_text())
  except (OSError,ValueError):return default
 def save(self):
  (self.root/'free-only-state.json').write_text(json.dumps(self.state,sort_keys=True,indent=2)+'\n')
 def endpoint(self,name):
  if name=='Cloudflare':
   account=self.env.get('CLOUDFLARE_ACCOUNT_ID','')
   if re.fullmatch(r'[a-fA-F0-9]{32}',account):
    return 'https://api.cloudflare.com/client/v4/accounts/'+account+'/ai/v1/chat/completions'
   return ''
  return ENDPOINTS.get(name,'')
 def route(self,name,model):
  return (name,self.endpoint(name),self.env.get(KEYS.get(name,''),''),model)
 def enabled(self,name):
  # OpenRouter is unconditionally free-only; false is an emergency off switch.
  if name=='OpenRouter':return self.env.get(FLAGS[name],'true')!='false'
  return self.env.get(FLAGS.get(name,''))=='true'
 def audit(self,name,model,reason):
  if not clean_id(model):model='invalid-model'
  key=name+'/'+model
  self.blocked.add((name,model))
  if self.state['disabled'].get(key)==reason:return
  self.state['disabled'][key]=reason; self.save()
  event={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'provider':name,'model':model,'reason':reason}
  with (self.root/'free-only-events.jsonl').open('a') as f:f.write(json.dumps(event)+'\n')
  if self.env.get('MODE') in ('scan','telegram') and self.notice and key not in self.notified:
   self.notified.add(key)
   try:self.notice('Free-only watchdog: '+name+' / '+model+' disabled ('+reason+'). No paid switch.')
   except Exception:pass
 def catalog(self,name,fresh=False):
  if not fresh and name in self.cache:return self.cache[name]
  result=set()
  try:
   key=self.env.get(KEYS[name],'')
   if name=='Cloudflare':
    base=self.endpoint(name).split('/ai/')[0]
    entries=[]
    for number in range(1,11):
     page=self.api(base+'/ai/models/search?per_page=100&page='+str(number),None,key)
     entries.extend(page.get('result',[]))
     info=page.get('result_info',{})
     if number>=info.get('total_pages',1):break
    page={'result':entries}
    source=re.sub(r'<(?:script|style)\b[^>]*>.*?</(?:script|style)>','',self.read_text(DOCS[name]),flags=re.I|re.S)
    doc=html.unescape(re.sub('<[^>]+>',' ',source)).lower()
    restricted=set()
    for paragraph in re.findall(r'<p\b[^>]*>(.*?)</p>',source,re.I|re.S):
     text=html.unescape(re.sub('<[^>]+>',' ',paragraph)).lower()
     if re.search(r'paid billing|paid.only|require.*(?:payment|billing|credit)|prepaid',text):
      restricted.update(re.findall(r'@cf/[a-z0-9_./+-]+',text))
    priced=set()
    for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',source,re.I|re.S):
     cells=re.findall(r'<t[hd]\b[^>]*>(.*?)</t[hd]>',row,re.I|re.S)
     if cells:priced.update(re.findall(r'@cf/[a-zA-Z0-9_./+-]+',html.unescape(re.sub('<[^>]+>',' ',cells[0]))))
    # Native models only. Partner/paid-only models are never auto-promoted.
    free_account_policy='10,000' in doc and 'free' in doc and 'workers paid' in doc
    if free_account_policy:
     for m in page.get('result',[]):
      model=m.get('name',''); task=m.get('task',{}).get('name','').lower()
      if model.startswith('@cf/') and model in priced and model.lower() not in restricted and task=='text generation' and not m.get('paid_only',False):result.add(model)
   else:
    url=CATALOGS[name]
    # Gemini accepts x-goog-api-key, not Bearer, on its native model catalog.
    page=self.api(url,None,key)
    if name=='OpenRouter':
     result={m['id'] for m in page.get('data',[]) if m.get('id','').endswith(':free') and zero_price(m)}
    elif name=='Groq':
     doc=re.sub(r'<(?:script|style)\b[^>]*>.*?</(?:script|style)>','',self.read_text(DOCS[name]),flags=re.I|re.S)
     sections=[]
     for table in re.findall(r'<table\b[^>]*>.*?</table>',doc,re.I|re.S):
      buttons=re.findall(r'<button\b([^>]*)>(.*?)</button>',table,re.I|re.S)
      active=[html.unescape(re.sub('<[^>]+>',' ',text)).strip() for attrs,text in buttons if re.search(r'aria-selected=["\']true|data-state=["\']active|\bhappy\b',attrs)]
      if active==['Free Plan Limits']:sections.append(table)
     match=re.search(r'<h[1-6]\b[^>]*>[^<]*Free Plan[^<]*</h[1-6]>(.*?)(?=<h[1-6]\b|$)',doc,re.I|re.S)
     if match:sections.append(match.group(1))
     section=' '.join(html.unescape(re.sub('<[^>]+>',' ',part)) for part in sections)
     result={m['id'] for m in page.get('data',[]) if m.get('active',True) and clean_id(m.get('id')) and re.search(r'(?<![\w/-])'+re.escape(m['id'])+r'(?![\w/-])',section)}
    elif name=='Gemini':
     doc=self.read_text(DOCS[name])
     # Official HTML and advertised Markdown share model-local pricing tables.
     sections=re.split(r'(?=<h2\b)|(?=^## )',doc,flags=re.I|re.M)
     for m in page.get('models',[]):
      model=m.get('name','').removeprefix('models/')
      if 'generateContent' not in m.get('supportedGenerationMethods',[]):continue
      for section in sections:
       heading=section.split('\n',1)[0] if section.startswith('## ') else section.split('</h2>',1)[0]
       if not re.search(r'(?<![\w-])'+re.escape(model)+r'(?![\w-])',heading):continue
       for table in re.findall(r'<table\b[^>]*>.*?</table>',section,re.I|re.S):
        headers=[];found=set()
        for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',table,re.I|re.S):
         cells=[html.unescape(re.sub('<[^>]+>',' ',v)).strip().lower() for v in re.findall(r'<t[hd]\b[^>]*>(.*?)</t[hd]>',row,re.I|re.S)]
         if any('free tier' in c for c in cells):headers=cells;continue
         index=next((i for i,c in enumerate(headers) if 'free tier' in c),-1)
         if index>=0 and len(cells)>index and cells[index]=='free of charge':
          if cells and 'input price' in cells[0]:found.add('input')
          if cells and 'output price' in cells[0]:found.add('output')
        if found=={'input','output'}:result.add(model)
  except Exception:
   result=set()  # Catalog/pricing outage must fail closed, including expired cache.
  result={m for m in result if clean_id(m)}; self.cache[name]=result
  return result
 def allowed(self,route,fresh=True):
  name,url,key,model=route
  if name=='Mock':return self.env.get('MODE') in ('router-test','watchdog-test') and url.startswith('http://127.0.0.1:')
  if (name,model) in self.blocked or name+'/'+model in self.state['disabled']:return False
  if not key or not clean_id(model) or url!=self.endpoint(name) or not self.enabled(name):
   self.audit(name,model,'free-only-guard');return False
  if name in ('NVIDIA','Cohere'):
   # No machine-readable current no-card price proof: do not assume a trial remains free.
   self.audit(name,model,'no-current-free-proof');return False
  if model not in self.catalog(name,fresh):
   self.audit(name,model,'catalog-not-free');return False
  return True
 def error(self,route,code,message):
  name,_,_,model=route
  if billing_failure(code,message):self.audit(name,model,'billing-blocked')
  elif code==429:self.blocked.add((name,model))
 def validate_response(self,route,result):
  if not isinstance(result,dict):raise SkipRoute()
  error=result.get('error') or result.get('errors')
  if error or result.get('success') is False:
   code=error.get('code',0) if isinstance(error,dict) else 0
   try:code=int(code)
   except (TypeError,ValueError):code=0
   self.error(route,code,json.dumps(error,ensure_ascii=True))
   raise SkipRoute()
  return result
 def infer(self,route,payload):
  if not self.allowed(route):raise SkipRoute()
  try:return self.validate_response(route,self.api(route[1],payload,route[2]))
  except urllib.error.HTTPError as exc:
   self.error(route,exc.code,exc.read(4096).decode(errors='replace'));raise SkipRoute() from None
 def extend(self,pool):
  known={(r[0],r[3]) for r in pool}; tail=[]
  for item in self.state.get('discovered',[]):
   name=item.get('provider'); model=item.get('model')
   if name not in ('OpenRouter','Cloudflare','Groq','Gemini') or not clean_id(model):continue
   route=self.route(name,model)
   if (name,model) not in known and self.allowed(route):tail.append(route);known.add((name,model))
  return pool+tail
 def discover(self,pool):
  today=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
  if self.state.get('checked')==today:return self.extend(pool)
  known={(r[0],r[3]) for r in pool}|{(i.get('provider'),i.get('model')) for i in self.state.get('discovered',[])}
  attempts=0
  for name in ('OpenRouter','Cloudflare','Groq','Gemini'):
   if not self.enabled(name) or not self.env.get(KEYS[name]):continue
   models=self.catalog(name,True)
   self.state.setdefault('catalog_counts',{})[name]=len(models)
   for model in sorted(models):
    if (name,model) in known or attempts>=4:continue
    route=self.route(name,model)
    if not self.allowed(route):continue
    attempts+=1
    try:
     result=self.infer(route,{'model':model,'max_tokens':16,'messages':[{'role':'user','content':'Reply OK only.'}],'stream':False})
     text=result['choices'][0]['message']['content']
     if not isinstance(text,str):continue
     if billing_failure(0,text):
      self.error(route,0,text);continue
     if text.strip().upper() not in ('OK','OK.','OK!'):continue
     self.state['discovered'].append({'provider':name,'model':model,'tested':today})
     known.add((name,model))
    except Exception:continue
  self.state['checked']=today;self.save()
  return self.extend(pool)
