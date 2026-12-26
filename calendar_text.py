"""Generate a small RFC 5545 event locally; no calendar connection."""
import datetime as dt
import re
import uuid
from zoneinfo import ZoneInfo


def fold(line):
    output=[]; part=''
    for ch in line:
        if len((part+ch).encode())>75:output.append(part);part=' '
        part+=ch
    return '\r\n'.join(output+[part])


def calendar_text(text,now=None):
    example='Bhai, use calendar: 2026-12-26 19:00 | 30 | Plan next video (IST).'
    m=re.fullmatch(r'calendar:\s*(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}) *\| *(\d{1,3}) *\| *([^\r\n]{1,120})',text.strip(),re.I)
    if not m:return example
    title=m[4].strip(); minutes=int(m[3]); utc=dt.timezone.utc
    if not title or not 1<=minutes<=720 or any(ord(c)<32 for c in title):return example
    try:
        start=dt.datetime.fromisoformat(m[1]+'T'+m[2]).replace(tzinfo=ZoneInfo('Asia/Kolkata')).astimezone(utc)
        end=start+dt.timedelta(minutes=minutes)
    except (ValueError,OverflowError):return example
    title=title.replace('\\','\\\\').replace(';','\\;').replace(',','\\,')
    stamp=lambda value:value.astimezone(utc).strftime('%Y%m%dT%H%M%SZ')
    lines=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Signal Desk//Owner event//EN','BEGIN:VEVENT','UID:'+str(uuid.uuid4())+'@signal-desk.invalid','DTSTAMP:'+stamp(now or dt.datetime.now(utc)),'DTSTART:'+stamp(start),'DTEND:'+stamp(end),'SUMMARY:'+title,'END:VEVENT','END:VCALENDAR']
    return '\r\n'.join(map(fold,lines))+'\r\n'
