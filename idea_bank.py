"""Owner idea bank with authenticated ciphertext only."""
import base64
import hashlib
import hmac
import json

LIMIT=20


class Ideas:
    def __init__(self,path,token):
        from cryptography.fernet import Fernet
        key=hmac.new(token.encode(),b'SignalDesk:ideas:v1',hashlib.sha256).digest()
        self.cipher=Fernet(base64.urlsafe_b64encode(key));self.path=path

    def read(self):
        if not self.path.exists():return []
        data=self.path.read_bytes()
        if len(data)>32000:raise ValueError('state size')
        return json.loads(self.cipher.decrypt(data))

    def add(self,uid,text):
        text=' '.join(text.split())
        if not 1<=len(text)<=160:raise ValueError('idea length')
        rows=self.read()
        if any(row['id']==uid for row in rows):return
        if len(rows)>=LIMIT:raise ValueError('bank full')
        rows.append({'id':uid,'text':text})
        tmp=self.path.with_suffix('.tmp');tmp.write_bytes(self.cipher.encrypt(json.dumps(rows,ensure_ascii=False).encode()));tmp.replace(self.path)

    def listing(self):
        rows=self.read()
        return 'Idea bank:\n'+'\n'.join(f'{i}. {row["text"]}' for i,row in enumerate(rows,1)) if rows else 'Bhai, idea bank abhi khaali hai.'
