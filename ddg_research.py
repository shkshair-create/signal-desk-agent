"""Keyless DuckDuckGo Instant Answer lookup; not a full web crawler."""
import re
import urllib.parse


def _text(value, limit):
    return ' '.join(value.split())[:limit] if isinstance(value,str) else ''


def _link(value):
    if not isinstance(value,str) or len(value)>700 or re.search(r'\s|[\x00-\x1f]|\\',value):return ''
    u=urllib.parse.urlsplit(value)
    return value if u.scheme=='https' and u.hostname and not u.username and not u.password else ''


def research_lookup(text,fetch):
    query=' '.join(text.split())
    if not 2<=len(query)<=180:return 'Bhai, 2–180 characters ka topic do.'
    params=urllib.parse.urlencode({'q':query,'format':'json','no_html':1,'skip_disambig':1})
    search='https://duckduckgo.com/?'+urllib.parse.urlencode({'q':query})
    try:
        doc=fetch('https://api.duckduckgo.com/?'+params)
        if not isinstance(doc,dict):raise ValueError('bad response')
        abstract=_text(doc.get('AbstractText'),950); source=_link(doc.get('AbstractURL'))
        rows=['DuckDuckGo Instant Answer (not a full web search)']
        if abstract and source:rows.extend([abstract,'Source: '+source])
        related=[]
        for item in (doc.get('RelatedTopics') or [])[:24]:
            if not isinstance(item,dict):continue
            for child in ((item.get('Topics') or [])[:6] if 'Topics' in item else [item]):
                if not isinstance(child,dict):continue
                label=_text(child.get('Text'),125); link=_link(child.get('FirstURL'))
                if label and link and link!=source and link not in [p[1] for p in related]:related.append((label,link))
                if len(related)>=3:break
            if len(related)>=3:break
        if related:rows.extend(['Related leads (not independently verified):']+[f'- {label} — {link}' for label,link in related])
        if len(rows)==1:rows.append('No usable Instant Answer found.')
        return '\n'.join(rows+['Open full results: '+search])
    except (OSError,TypeError,ValueError,KeyError):
        return 'Bhai, DuckDuckGo Instant Answer abhi available nahi. Full results: '+search
