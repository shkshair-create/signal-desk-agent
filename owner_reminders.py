"""Owner reminders; only authenticated ciphertext is written to Git."""
import base64
import datetime as dt
import hashlib
import hmac
import json
import re
from zoneinfo import ZoneInfo

ZONE = ZoneInfo('Asia/Kolkata')
UTC = dt.timezone.utc


def parse_reminder(text, now):
    s=text.strip()
    m=re.fullmatch(r'reminder:\s*(\d{1,2}):(\d{2})(?:\s*[-–:]\s*(.{1,200}))?',s,re.I)
    if m:
        hour,minute=int(m[1]),int(m[2]); note=m[3] or 'Yaad dilane ka waqt ho gaya.'
    else:
        m=re.fullmatch(r'(subah|dopahar|shaam|raat)\s+(\d{1,2})(?::(\d{2}))?\s+baje\s+yaad\s+dila(?:na)?(?:\s*[:–-]\s*(.{1,200}))?',s,re.I)
        if not m:return None
        hour,minute=int(m[2]),int(m[3] or '0')
        if not 1<=hour<=12:raise ValueError('hour')
        hour=hour%12+(12 if m[1].lower()!='subah' else 0)
        note=m[4] or 'Yaad dilane ka waqt ho gaya.'
    if not (0<=hour<=23 and 0<=minute<=59):raise ValueError('time')
    local=now.astimezone(ZONE)
    due=local.replace(hour=hour,minute=minute,second=0,microsecond=0)
    if due<=local:due+=dt.timedelta(days=1)
    return int(due.timestamp()),note.strip()


class ReminderStore:
    def __init__(self,path,token):
        from cryptography.fernet import Fernet
        key=hmac.new(token.encode(),b'SignalDesk:reminders:v1',hashlib.sha256).digest()
        self.cipher=Fernet(base64.urlsafe_b64encode(key)); self.path=path

    def load(self):
        if not self.path.exists():return []
        blob=self.path.read_bytes()
        if len(blob)>100_000:raise ValueError('state size')
        return json.loads(self.cipher.decrypt(blob))

    def save(self,rows):
        tmp=self.path.with_suffix('.tmp')
        tmp.write_bytes(self.cipher.encrypt(json.dumps(rows,ensure_ascii=False).encode()))
        tmp.replace(self.path)

    def add(self,uid,due,note):
        rows=self.load()
        if any(r['id']==uid for r in rows):return
        if len(rows)>=25:raise ValueError('reminder limit')
        self.save(rows+[dict(id=uid,due=due,note=note)])

    def deliver(self,now,send):
        rows=self.load()
        for row in sorted(rows,key=lambda r:r['due']):
            if row['due']>now.timestamp(): break
            send('Bhai, reminder: '+row['note'])
            rows.remove(row)
            self.save(rows)
