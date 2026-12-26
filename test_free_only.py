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
   'Groq':'<h2>Free Plan</h2><table><tr><td>groq-new</td></tr></table><h2>Paid Plan</h2><p>paid-model</p>',
   'Cloudflare':'10,000 neurons free. Upgrade to Workers Paid.',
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

if __name__=='__main__':unittest.main(verbosity=2)
