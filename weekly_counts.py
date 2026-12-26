"""Aggregate operational counts; never record messages or identifiers."""
import datetime as dt
import json
import urllib.parse

UTC=dt.timezone.utc
VIDEO='https://api.github.com/repos/shkshair-create/signal-desk-agent/actions/workflows/video.yml/runs'


class Counts:
    def __init__(self,path):self.path=path

    def load(self):
        return json.loads(self.path.read_text()) if self.path.exists() else {}

    def add(self,kind,now):
        if kind not in ('scans','replies'):raise ValueError('counter kind')
        day=now.astimezone(UTC).date(); rows=self.load()
        rows={k:v for k,v in rows.items() if k>=(day-dt.timedelta(days=30)).isoformat()}
        row=rows.setdefault(day.isoformat(),{}); row[kind]=row.get(kind,0)+1
        tmp=self.path.with_suffix('.tmp'); tmp.write_text(json.dumps(rows,sort_keys=True)); tmp.replace(self.path)

    def summary(self,now,fetch):
        today=now.astimezone(UTC).date(); start=(today-dt.timedelta(days=6)).isoformat()
        end=today.isoformat(); rows=self.load()
        window=[v for k,v in rows.items() if start<=k<=end]
        scans=sum(v.get('scans',0) for v in window); replies=sum(v.get('replies',0) for v in window)
        url=VIDEO+'?'+urllib.parse.urlencode({'created':start+'..'+end,'status':'success','per_page':1})
        try:
            videos=fetch(url)['total_count']
            if type(videos) is not int or videos<0:raise ValueError('invalid video count')
        except (OSError,ValueError,KeyError,TypeError):videos='unavailable'
        return f'Bhai, {start} to {end} UTC (7 calendar days): scan attempts {scans}, confirmed command replies {replies}, successful video runs {videos}. Scan/reply totals only cover recorded activity after counting was enabled; no backfill.'
