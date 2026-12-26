"""Local adaptation of the MCP Time tool's timezone-conversion feature."""
import datetime as dt
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ZONE=r'(?:UTC|[A-Za-z][A-Za-z0-9_+-]*(?:/[A-Za-z0-9_+-]+){1,3})'


def timezone_reply(text):
    m=re.fullmatch(r'timezone:\s*(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})\s+('+ZONE+r')\s*->\s*('+ZONE+r')',text.strip())
    if not m:return 'Bhai, use timezone: 2026-12-26 19:00 Asia/Kolkata -> Europe/London'
    try:
        wall=dt.datetime.fromisoformat(m[1]+'T'+m[2]); src=ZoneInfo(m[3]); dst=ZoneInfo(m[4]); utc=dt.timezone.utc
        moments=set()
        for fold in (0,1):
            moment=wall.replace(tzinfo=src,fold=fold).astimezone(utc)
            if moment.astimezone(src).replace(tzinfo=None)==wall:moments.add(moment)
        if not moments:return 'Bhai, local time does not exist because clocks move forward.'
        if len(moments)>1:return 'Bhai, this local time occurs twice. Pick an unambiguous time.'
        target=moments.pop().astimezone(dst)
        return f'{m[1]} {m[2]} {m[3]} → {target.isoformat(timespec="minutes")} {m[4]}'
    except (ValueError,ZoneInfoNotFoundError,OverflowError):
        return 'Bhai, check the date, time and IANA zone names.'
