"""Daily provider health, standard library only; no paid calls or model probes."""
import datetime as dt
import json
import pathlib
import re

UTC = dt.timezone.utc
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
FIRST_DAY = '2026-12-27'
PROVIDERS = {'OpenRouter', 'Gemini', 'Groq', 'Cloudflare', 'NVIDIA', 'Cohere', 'Mock'}

def clock():
    return dt.datetime.now(UTC)

def read_events(root):
    try:
        lines = (pathlib.Path(root) / 'health-events.jsonl').read_text().splitlines()[-2000:]
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            item = json.loads(line)
            when = dt.datetime.fromisoformat(item['utc'])
            if when.tzinfo is None or item['provider'] not in PROVIDERS:
                continue
            if not re.fullmatch(r'[A-Za-z0-9@_~./:+-]{1,180}', item['model']):
                continue
            if item['result'] not in ('ok', 'failed'):
                continue
            out.append(item)
        except (ValueError, KeyError, TypeError):
            continue
    return out

def record(provider, model, ok, *, mode, root='.', now=None):
    if mode not in ('scan', 'telegram') or provider not in PROVIDERS:
        return
    if not isinstance(model, str) or not re.fullmatch(r'[A-Za-z0-9@_~./:+-]{1,180}', model):
        return
    now = now or clock()
    try:
        rows = [r for r in read_events(root)
                if 0 <= (now - dt.datetime.fromisoformat(r['utc'])).total_seconds() < 7 * 86400]
        rows.append({'utc': now.isoformat(), 'provider': provider, 'model': model,
                     'result': 'ok' if ok else 'failed'})
        (pathlib.Path(root) / 'health-events.jsonl').write_text(
            ''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows[-2000:]))
    except (OSError, ValueError, TypeError):
        pass  # Monitoring must never break the existing command.

def report(root='.', now=None):
    now = now or clock()
    totals = {}
    for row in read_events(root):
        if 0 <= (now - dt.datetime.fromisoformat(row['utc'])).total_seconds() < 86400:
            key = row['provider'] + '/' + row['model']
            counts = totals.setdefault(key, {'ok': 0, 'failed': 0})
            counts[row['result']] += 1
    lines = ['Bhai, rozana dimaag health report (pichhle 24 ghante):']
    for name, counts in sorted(totals.items())[:20]:
        lines.append(name[:150] + ': chala ' + str(counts['ok']) + ', fail ' + str(counts['failed']))
    if not totals:
        lines.append('Koi recorded model attempt nahi; sab healthy hone ka proof nahi.')
    lines.append('Sirf recorded attempts; skipped/disabled/untested models ka haal unknown. Max 2000 events; top 20 model names, alphabetical. No new probes.')
    return '\n'.join(lines)[:3900]

def maybe_daily(send, *, mode, root='.', now=None):
    """send(text) must raise on failure. Delivery is at-least-once after 09:00 IST."""
    if mode != 'telegram':
        return False
    now = now or clock()
    local = now.astimezone(IST)
    today = local.date().isoformat()
    if today < FIRST_DAY or local.hour < 9:
        return False
    path = pathlib.Path(root) / 'health-last-report.txt'
    try:
        if path.read_text().strip() == today:
            return False
    except OSError:
        pass
    try:
        send(report(root, now))
        path.write_text(today + '\n')
    except Exception:
        return False
    return True

if __name__ == '__main__':
    import sys
    if sys.argv[1:] != ['--test']:
        raise SystemExit('Only --test is supported; production is called by Signal Desk.')
    import tempfile
    import unittest
    from unittest.mock import Mock, patch

    class HealthTests(unittest.TestCase):
        def setUp(self):
            self.tmp = tempfile.TemporaryDirectory()
            self.addCleanup(self.tmp.cleanup)
            self.root = self.tmp.name
            self.now = dt.datetime(2026, 12, 27, 4, 0, tzinfo=UTC)
        def event(self, ok=True, **kw):
            record('Groq', 'mock-model', ok, mode=kw.pop('mode', 'telegram'),
                   root=self.root, now=kw.pop('now', self.now), **kw)
        def test_success_and_failure(self):
            self.event(); self.event(False)
            self.assertIn('chala 1, fail 1', report(self.root, self.now))
        def test_window_and_future(self):
            self.event(now=self.now-dt.timedelta(days=1))
            self.event(now=self.now+dt.timedelta(seconds=1))
            self.assertIn('Koi recorded', report(self.root, self.now))
        def test_corrupt_rows(self):
            (pathlib.Path(self.root)/'health-events.jsonl').write_text('bad\n{}\nnull\n')
            self.event(); self.assertIn('chala 1', report(self.root, self.now))
        def test_test_mode_writes_nothing(self):
            self.event(mode='smoke'); self.assertEqual(read_events(self.root), [])
        def test_no_raw_payloads(self):
            self.event(False)
            self.assertEqual(set(read_events(self.root)[0]), {'utc','provider','model','result'})
        def test_once_per_day(self):
            send=Mock()
            self.assertTrue(maybe_daily(send,mode='telegram',root=self.root,now=self.now))
            self.assertFalse(maybe_daily(send,mode='telegram',root=self.root,now=self.now))
            send.assert_called_once()
        def test_delivery_error_does_not_mark_sent(self):
            send=Mock(side_effect=RuntimeError('mock failure'))
            self.assertFalse(maybe_daily(send,mode='telegram',root=self.root,now=self.now))
            self.assertFalse((pathlib.Path(self.root)/'health-last-report.txt').exists())
        def test_before_time_and_first_day(self):
            send=Mock()
            for when in (self.now-dt.timedelta(hours=2), self.now-dt.timedelta(days=1)):
                self.assertFalse(maybe_daily(send,mode='telegram',root=self.root,now=when))
            send.assert_not_called()
        def test_non_telegram_never_sends(self):
            send=Mock()
            for mode in ('smoke','scan','router-test','watchdog-test'):
                self.assertFalse(maybe_daily(send,mode=mode,root=self.root,now=self.now))
            send.assert_not_called()
        def test_bound_and_bad_model(self):
            record('Groq','bad secret value',True,mode='telegram',root=self.root,now=self.now)
            self.assertEqual(read_events(self.root), [])
            rows=[{'utc':self.now.isoformat(),'provider':'Groq','model':'mock-model','result':'ok'}]*2001
            (pathlib.Path(self.root)/'health-events.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
            self.event(); self.assertEqual(len(read_events(self.root)),2000)
        def brain_namespace(self, responses):
            import ast
            text=pathlib.Path('.github/workflows/signal-desk.yml').read_text()
            source=text.split("python3 - <<'PY'\n",1)[1].split('          PY',1)[0]
            source='\n'.join(line[10:] for line in source.splitlines())
            node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='brain')
            import urllib.error
            ns={'router_attempted':True,'watchdog':Mock(allowed=Mock(return_value=True)),
                'router':Mock(ask=Mock(return_value=(None,None))), 'blocked':set(),
                'api':Mock(side_effect=responses), 'E':{'MODE':'telegram'}, 'urllib':urllib, 'json':json,
                'health_event':lambda p,m,ok:record(p,m,ok,mode='telegram',root=self.root,now=self.now)}
            exec(compile(ast.Module(body=[node],type_ignores=[]),'isolated-brain','exec'),ns)
            return ns
        def test_real_brain_mock_fallback_records_both(self):
            ns=self.brain_namespace([RuntimeError('mock timeout'),{'choices':[{'message':{'content':'mock answer'}}]}])
            pool=[('Groq','unused','mock-only','mock-a'),('Gemini','unused','mock-only','mock-b')]
            self.assertEqual(ns['brain'](pool,'mock',{}),('mock answer','mock-b'))
            rows=read_events(self.root)
            self.assertEqual([r['result'] for r in rows],['failed','ok'])
            self.assertEqual(ns['api'].call_count,2)
        def test_real_brain_empty_response_is_failure(self):
            ns=self.brain_namespace([{'choices':[{'message':{'content':''}}]}])
            self.assertEqual(ns['brain']([('Groq','unused','mock-only','mock-a')],'mock',{}),(None,None))
            self.assertEqual(read_events(self.root)[0]['result'],'failed')
        def test_no_network_during_mock_delivery(self):
            with patch('urllib.request.urlopen',side_effect=AssertionError('Network forbidden')):
                self.event(); send=Mock()
                self.assertTrue(maybe_daily(send,mode='telegram',root=self.root,now=self.now))
                self.assertIn('Groq/mock-model',send.call_args.args[0])
    unittest.main(argv=[sys.argv[0]], verbosity=2)
