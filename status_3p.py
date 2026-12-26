"""Offline status drafts inspired by Anthropic internal-comms 3P guidance.

Upstream: https://github.com/anthropics/skills/tree/main/skills/internal-comms
This implementation uses only owner-supplied facts and never sends externally.
"""
import re

FIELDS={'progress':'Progress','plans':'Plans','problems':'Problems'}


def status_3p(message):
    match=re.match(r'^status3p\s*:\s*',message,re.I)
    if not match:return None
    body=message[match.end():]
    if len(body)>2000:return 'Bhai, status draft ke liye 2,000 characters se kam likho.'
    values={}
    for line in body.splitlines():
        key,sep,value=line.partition(':')
        key=key.strip().lower()
        if sep and key in FIELDS and value.strip():
            values.setdefault(key,[]).append(value.strip())
    if not values:return 'Bhai, har item apni line par likho: progress: ..., plans: ..., problems: ...'
    parts=['3P status draft']
    for key,title in FIELDS.items():
        entries=values.get(key) or ['Not provided']
        parts.append(title+'\n'+'\n'.join('- '+v for v in entries))
    return '\n\n'.join(parts)
