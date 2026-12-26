import io
import json
import pathlib
import socket
import tempfile
import unittest
import urllib.error
from unittest.mock import patch
from free_only import Watchdog, SkipRoute, billing_failure

class FreeOnlyTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.env={'MODE':'watchdog-test','OPENROUTER_API_KEY':'mock-key','GROQ_API_KEY':'mock-key',
   'GEMINI_API_KEY':'mock-key','CLOUDFLARE_API_TOKEN':'mock-key','CLOUDFLARE_ACCOUNT_ID':'a'*32,
   'GROQ_FREE_ONLY':'true','GEMINI_FREE_ONLY':'true','CLOUDFLARE_FREE_ONLY':'true'}
  self.items=[{'id':'vendor/new:free','pricing':{'prompt':'0','completion':'0'}}]
  self.calls=[];self.notices=[];self.failure=None
  self.docs={
   'Groq':'<table><tr><th><button class="happy bg-black">Free Plan Limits</button><button>Developer Plan Limits</button></th></tr><tr><th>MODEL ID</th></tr><tr><td>groq-new</td></tr></table>',
   'Cloudflare':'<p>10,000 neurons free. Upgrade to Workers Paid.</p><p>Some models require a paid billing method: <code>@cf/paid</code>.</p><table><tr><td>@cf/new</td><td>100 neurons</td></tr><tr><td>@cf/paid</td><td>100 neurons</td></tr></table>',
   'Gemini':'<h2>gemini-new</h2><table><tr><th>Price</th><th>Free Tier</th><th>Paid Tier</th></tr><tr><td>Input price</td><td>Free of charge</td><td>$1</td></tr><tr><td>Output price</td><td>Free of charge</td><td>$2</td></tr></table>'}
  self.w=Watchdog(self.env,self.api,self.doc,self.tmp.name,self.notices.append)
  self.net=patch.object(socket.socket,'connect',side_effect=AssertionError('network forbidden'));self.net.start();self.addCleanup(self.net.stop)
 def doc(self,url):
  from free_only import DOCS
  return self.docs[next(k for k,v in DOCS.items() if v==url)]
 def api(self,url,data=None,key=None):
  if data is not None:
   self.calls.append((url,data))
   if self.failure:raise self.failure
   return {'choices':[{'message':{'content':'OK'}}]}
  if 'openrouter.ai' in url:return {'data':self.items}
  if 'groq.com' in url:return {'data':[{'id':'groq-new'},{'id':'paid-model'}]}
  if 'googleapis.com' in url:return {'models':[{'name':'models/gemini-new','supportedGenerationMethods':['generateContent']}]}
  if 'cloudflare.com' in url:return {'result':[{'name':'@cf/new','task':{'name':'Text Generation'}},{'name':'@partner/paid','task':{'name':'Text Generation'}},{'name':'@cf/paid','paid_only':True,'task':{'name':'Text Generation'}}]}
  raise AssertionError('unknown metadata URL')
 def route(self):return self.w.route('OpenRouter','vendor/new:free')
 def http(self,code,text):return urllib.error.HTTPError('https://mock.invalid',code,'mock',{},io.BytesIO(text.encode()))
 def test_free_catalog_accepts(self):self.assertTrue(self.w.allowed(self.route()))
 def test_paid_tag_rejected(self):
  self.items=[{'id':'vendor/new','pricing':{'prompt':'0','completion':'0'}}]
  self.assertFalse(self.w.allowed(self.route()))
 def test_changed_price_rejected_before_inference(self):
  self.assertTrue(self.w.allowed(self.route()));self.items[0]['pricing']['prompt']='1'
  with self.assertRaises(SkipRoute):self.w.infer(self.route(),{'model':'vendor/new:free'})
  self.assertEqual(self.calls,[])
 def test_missing_price_rejected(self):
  self.items[0]['pricing']={};self.assertFalse(self.w.allowed(self.route()))
 def test_extra_price_rejected(self):
  self.items[0]['pricing']['request']='1';self.assertFalse(self.w.allowed(self.route()))
 def test_catalog_outage_fails_closed(self):
  self.assertTrue(self.w.allowed(self.route()));self.w.api=lambda *a: (_ for _ in ()).throw(TimeoutError())
  self.assertFalse(self.w.allowed(self.route()))
 def test_all_non_openrouter_routes_need_guard(self):
  for name in ('Groq','Gemini','Cloudflare','NVIDIA','Cohere'):
   self.assertFalse(self.w.allowed(self.w.route(name,'unproved')))
 def test_no_card_trial_is_not_assumed(self):
  self.env.update(NVIDIA_TRIAL_ONLY='true',NVIDIA_API_KEY='mock',COHERE_TRIAL_ONLY='true',COHERE_API_KEY='mock')
  for name in ('NVIDIA','Cohere'):self.assertFalse(self.w.allowed(self.w.route(name,'trial')))
 def test_endpoint_cannot_be_redirected(self):
  name,url,key,model=self.route();self.assertFalse(self.w.allowed((name,'https://evil.invalid',key,model)))
 def test_402_persists_and_prevents_retry(self):
  self.failure=self.http(402,'payment required secret-key')
  with self.assertRaises(SkipRoute):self.w.infer(self.route(),{})
  self.failure=None
  with self.assertRaises(SkipRoute):self.w.infer(self.route(),{})
  self.assertEqual(len(self.calls),1)
  logs=(pathlib.Path(self.tmp.name)/'free-only-events.jsonl').read_text()
  self.assertNotIn('secret-key',logs);self.assertNotIn('mock-key',logs)
  other=Watchdog(self.env,self.api,self.doc,self.tmp.name)
  self.assertFalse(other.allowed(self.route()))
 def test_billing_text_on_403(self):
  self.w.error(self.route(),403,'billing disabled');self.assertFalse(self.w.allowed(self.route()))
 def test_plain_429_is_run_only(self):
  self.w.error(self.route(),429,'rate limit exceeded');self.assertIn(('OpenRouter','vendor/new:free'),self.w.blocked)
  self.assertEqual(self.w.state['disabled'],{})
 def test_paid_quota_429_persists(self):
  self.w.error(self.route(),429,'quota exhausted; upgrade paid plan');self.assertTrue(self.w.state['disabled'])
 def test_billing_classifier(self):
  self.assertTrue(billing_failure(500,'insufficient credits'));self.assertFalse(billing_failure(429,'too many requests'))
 def test_notice_production_only_and_deduplicated(self):
  self.env['MODE']='telegram';self.w.audit('Groq','new','billing-blocked');self.w.audit('Groq','new','billing-blocked')
  self.assertEqual(len(self.notices),1)
 def test_test_mode_never_notifies(self):
  self.w.audit('Groq','new','billing-blocked');self.assertEqual(self.notices,[])
 def test_discovery_four_providers_and_tail_order(self):
  pool=[self.w.route('OpenRouter','existing:free')]
  result=self.w.discover(pool)
  self.assertEqual(result[0],pool[0]);self.assertEqual(len(self.w.state['discovered']),4)
  self.assertEqual({r[0] for r in result[1:]},{'OpenRouter','Cloudflare','Groq','Gemini'})
  self.assertEqual(len(self.calls),4)
  self.w.discover(pool);self.assertEqual(len(self.calls),4)
 def test_discovery_429_skipped(self):
  self.failure=self.http(429,'rate limited');self.assertEqual(self.w.discover([]),[])
  self.assertEqual(self.w.state['discovered'],[])
 def test_discovery_timeout_skipped(self):
  self.failure=TimeoutError();self.assertEqual(self.w.discover([]),[])
 def test_paid_or_unproved_catalog_not_promoted(self):
  self.docs['Groq']='<h2>Paid Plan</h2>groq-new';self.docs['Gemini']=self.docs['Gemini'].replace('Free of charge','$1')
  self.docs['Cloudflare']='Paid only';self.items=[]
  self.assertEqual(self.w.discover([]),[]);self.assertEqual(self.calls,[])
 def test_mock_disallowed_in_production(self):
  self.env['MODE']='telegram';self.assertFalse(self.w.allowed(('Mock','http://127.0.0.1:1','mock','m')))
 def test_workflow_compiles_and_guards_all_inference(self):
  path=pathlib.Path('.github/workflows/signal-desk.yml')
  if not path.exists():self.skipTest('workflow not present')
  source=path.read_text().split("python3 - <<'PY'\n",1)[1].split('\n          PY',1)[0]
  source='\n'.join(line[10:] if line.startswith(' '*10) else line for line in source.splitlines())
  compile(source,'signal-desk-inline','exec')
  self.assertIn('watchdog.infer(route,data)',source)
  self.assertIn('watchdog.allowed(r)',source)
  self.assertIn('watchdog.error(selected_route,e.code,message)',source)

 def test_decimal_tiny_positive_price_is_not_zero(self):
  self.items[0]['pricing']['prompt']='1e-9999';self.assertFalse(self.w.allowed(self.route()))
 def test_http_200_billing_error_disables(self):
  self.w.api=lambda *args:{'error':{'code':'402','message':'payment required secret-value'}}
  with self.assertRaises(SkipRoute):self.w.infer(self.route(),{})
  self.assertIn('OpenRouter/vendor/new:free',self.w.state['disabled'])
  self.assertEqual(self.calls,[])
 def test_cloudflare_error_array_disables(self):
  route=self.w.route('Cloudflare','@cf/new')
  with self.assertRaises(SkipRoute):self.w.validate_response(route,{'success':False,'errors':[{'message':'billing required'}]})
  self.assertIn(('Cloudflare','@cf/new'),self.w.blocked)
 def test_http_200_rate_limit_not_promoted(self):
  with self.assertRaises(SkipRoute):self.w.validate_response(self.route(),{'error':{'code':429,'message':'rate limit'}})
  self.assertIn(('OpenRouter','vendor/new:free'),self.w.blocked)
  self.assertEqual(self.w.state['disabled'],{})
 def test_catalog_alias_tilde_supported(self):
  self.items=[{'id':'~owner/new:free','pricing':{'prompt':'0','completion':'0'}}]
  self.assertTrue(self.w.allowed(self.w.route('OpenRouter','~owner/new:free')))
 def test_groq_paid_active_table_rejected(self):
  self.docs['Groq']=self.docs['Groq'].replace('class="happy bg-black">Free','>Free').replace('<button>Developer','<button class="happy bg-black">Developer')
  self.assertEqual(self.w.catalog('Groq',True),set())
 def test_cloudflare_paid_exception_without_metadata_marker(self):
  api=self.api
  def catalog(url,data=None,key=None):
   value=api(url,data,key)
   if 'cloudflare.com' in url:
    for item in value['result']:item.pop('paid_only',None)
   return value
  self.w.api=catalog
  self.assertEqual(self.w.catalog('Cloudflare',True),{'@cf/new'})
 def test_unpriced_cloudflare_model_rejected(self):
  self.docs['Cloudflare']=self.docs['Cloudflare'].replace('@cf/new','@cf/other')
  self.assertNotIn('@cf/new',self.w.catalog('Cloudflare',True))
 def test_gemini_markdown_pricing_supported(self):
  self.docs['Gemini']=self.docs['Gemini'].replace('<h2>gemini-new</h2>','## Friendly Name {#gemini-new}\n')
  self.assertEqual(self.w.catalog('Gemini',True),{'gemini-new'})
 def test_gemini_no_cross_table_price_borrowing(self):
  self.docs['Gemini']='<h2>gemini-new</h2><table><tr><th>Feature</th><th>Free Tier</th></tr><tr><td>Input price</td><td>Free of charge</td></tr></table><table><tr><th>Feature</th><th>Free Tier</th></tr><tr><td>Output price</td><td>Free of charge</td></tr></table>'
  self.assertEqual(self.w.catalog('Gemini',True),set())
 def test_success_automatically_activates_without_owner_callback(self):
  self.env['MODE']='telegram'
  result=self.w.discover([])
  self.assertEqual(len(result),4);self.assertEqual(self.notices,[])
  self.assertEqual(len(self.w.extend([])),4)
 def test_command_aliases_and_new_model_admission(self):
  import ast
  path=pathlib.Path('.github/workflows/signal-desk.yml')
  source=path.read_text().split("python3 - <<'PY'\n",1)[1].split('\n          PY',1)[0]
  source='\n'.join(line[10:] if line.startswith(' '*10) else line for line in source.splitlines())
  tree=ast.parse(source)
  command=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='telegram_command')
  namespace={};exec(compile(ast.Module(body=[command],type_ignores=[]),'commands','exec'),namespace)
  for text,expected in {'news nikalo':'/scan','scan karo':'/scan','khabrein dikhao':'/scan','kya haal':'/start','haal bata':'/start','madad':'/help','/scan':'/scan','/start':'/start','/help':'/help'}.items():
   self.assertEqual(namespace['telegram_command'](text),expected)
  route=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='routes')
  from types import SimpleNamespace
  guard=SimpleNamespace(discover=lambda p:p,extend=lambda p:p,allowed=lambda r:True)
  namespace={'E':{'MODE':'telegram','OPENROUTER_API_KEY':'mock'},'watchdog':guard}
  exec(compile(ast.Module(body=[route],type_ignores=[]),'routes','exec'),namespace)
  selected=namespace['routes']()
  self.assertEqual(len(selected),9)
  self.assertNotIn('brand-new:free',[r[3] for r in selected])

 def test_paid_like_probe_text_never_activates(self):
  api=self.api
  def response(url,data=None,key=None):
   if data is not None:return {'choices':[{'message':{'content':'Payment required; add a credit card'}}]}
   return api(url,data,key)
  self.w.api=response
  self.assertEqual(self.w.discover([]),[])
 def test_non_acknowledgement_probe_never_activates(self):
  api=self.api
  def response(url,data=None,key=None):
   if data is not None:return {'choices':[{'message':{'content':'unusable reply'}}]}
   return api(url,data,key)
  self.w.api=response
  self.assertEqual(self.w.discover([]),[])

if __name__=='__main__':unittest.main(verbosity=2)
