"""Free Tools Ustaad: keyless daily digest, callable on demand."""
import datetime as dt
import html
import json
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def _read(url):
    with urlopen(Request(url, headers={'User-Agent': 'SignalDesk-FreeTools/1.0'}), timeout=8) as response:
        return response.read(3_000_000).decode('utf-8', errors='replace')


def _hn(read, now):
    query = urlencode({'tags': '(story,show_hn)', 'numericFilters': 'created_at_i>'+str(int(now.timestamp())-86400), 'hitsPerPage': 40})
    hits = json.loads(read('https://hn.algolia.com/api/v1/search?'+query))['hits']
    return [(html.unescape(' '.join(row['title'].split()))[:140], 'https://news.ycombinator.com/item?id='+row['objectID'])
            for row in hits if row.get('title') and str(row.get('objectID','')).isdigit()
            and re.search(r'\b(free|open.source|tool|show hn|linux|python|release|cli|github)\b', row['title'], re.I)][:3]


def _github(read):
    page = read('https://github.com/trending?since=daily')
    paths = re.findall(r'<h2\b[^>]*>\s*<a\b[^>]*\bhref="(/[-\w.]+/[-\w.]+)"', page, re.I)
    return [(path[1:], 'https://github.com'+path) for path in list(dict.fromkeys(paths))[:3]]


def digest(*, read=_read, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    lines = ['Free Tools Ustaad — '+now.date().isoformat()+' (UTC)']
    for label, source in [('Hacker News — tech aur tools', lambda: _hn(read, now)), ('GitHub — aaj ke trending repos', lambda: _github(read))]:
        lines.append(label)
        try:
            items = source()
        except (OSError, ValueError, TypeError, KeyError):
            items = None
        if items is None:
            lines.append('Source abhi dastiyab nahi.')
        elif not items:
            lines.append('Aaj koi item nahi mila.')
        else:
            lines.extend('- '+title+' — '+url for title, url in items)
    lines.append('Istemaal se pehle license aur free plan check kar lein.')
    return '\n'.join(lines)


if __name__ == '__main__':
    def fixture(url):
        if 'algolia.com' in url:
            return '{"hits":[{"title":"Show HN: Free tool","objectID":"123"}]}'
        return '<h2><a href="/sample/tool">sample/tool</a></h2>'
    output = digest(read=fixture)
    assert 'item?id=123' in output and 'https://github.com/sample/tool' in output
    print(output)
