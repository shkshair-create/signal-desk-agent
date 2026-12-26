"""Locally strip common marketing parameters; never fetch or expand URLs."""
import re
from urllib.parse import unquote_plus,urlsplit,urlunsplit

TRACK={'fbclid','gclid','dclid','msclkid','igshid','mc_cid','mc_eid'}
SIG={'sig','signature','token','policy','key-pair-id','oauth_signature','hmac'}


def clean_link(text):
    url=text.split(':',1)[-1].strip()
    error='Bhai, use clean link: https://example.org/page?utm_source=example'
    if not 1<=len(url)<=1600 or re.search(r'[\s\\\x00-\x1f]',url):return error
    try:
        u=urlsplit(url)
        if u.scheme not in ('http','https') or not u.hostname or u.username or u.password:return error
        parts=u.query.split('&') if u.query else []
        keys=[unquote_plus(p.partition('=')[0]).lower() for p in parts]
        if any(k in SIG or k.startswith(('x-amz-','x-goog-')) for k in keys):return 'Bhai, signed or token-bearing URL unchanged. Do not share it publicly.'
        clean='&'.join(p for p,k in zip(parts,keys) if not (k in TRACK or k.startswith('utm_')))
        return urlunsplit((u.scheme,u.netloc,u.path,clean,u.fragment))
    except ValueError:return error
