"""Local approval ledger; fail closed on uncertain external outcome. No bulk API."""
from __future__ import annotations
import base64, hashlib, hmac, json, re, secrets, sqlite3, time
from contextlib import contextmanager
from dataclasses import dataclass
from email.message import EmailMessage
from pathlib import Path
from .drafting import Draft, validate
from .evidence import Candidate, Job

EMAIL=re.compile(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+\Z")
@dataclass(frozen=True)
class Envelope:
    recipient: str
    subject: str
    body: str
    attachment: bytes=b""
    def __post_init__(self):
        if not EMAIL.fullmatch(self.recipient) or any(c in self.subject for c in "\r\n") or not self.subject.strip() or not self.body.strip():
            raise ValueError("Exactly one valid recipient and message required")
        if self.attachment and (len(self.attachment)>10_000_000 or not self.attachment.startswith(b"%PDF-")): raise ValueError("Attachment must be a PDF <=10 MB")
    def digest(self):
        raw=json.dumps([self.recipient.lower(),self.subject,self.body,hashlib.sha256(self.attachment).hexdigest()],ensure_ascii=False,separators=(",",":"))
        return hashlib.sha256(raw.encode()).hexdigest()

class MockTransport:
    mode="mock"
    def __init__(self): self.calls=0
    def send(self,envelope):
        self.calls+=1
        return "mock-"+envelope.digest()[:16]

class GmailTransport:
    mode="gmail"
    def __init__(self,service): self.service=service
    @classmethod
    def from_token(cls,token_path):
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        creds=Credentials.from_authorized_user_file(str(token_path),["https://www.googleapis.com/auth/gmail.send"])
        return cls(build("gmail","v1",credentials=creds,cache_discovery=False))
    def send(self,envelope):
        m=EmailMessage();m["To"]=envelope.recipient;m["Subject"]=envelope.subject;m.set_content(envelope.body)
        if envelope.attachment: m.add_attachment(envelope.attachment,maintype="application",subtype="pdf",filename="resume.pdf")
        raw=base64.urlsafe_b64encode(m.as_bytes()).decode()
        res=self.service.users().messages().send(userId="me",body={"raw":raw}).execute(num_retries=0)
        if not res.get("id"): raise RuntimeError("Unknown provider outcome")
        return res["id"]

class Ledger:
    def __init__(self,path: Path):
        self.path=path
        path.parent.mkdir(parents=True,exist_ok=True)
        with self.tx() as c:
            c.executescript("""CREATE TABLE IF NOT EXISTS secret(key TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS suppression(recipient TEXT PRIMARY KEY);
                CREATE TABLE IF NOT EXISTS approvals(token TEXT PRIMARY KEY,digest TEXT NOT NULL,recipient TEXT NOT NULL,mode TEXT NOT NULL,expires REAL NOT NULL,status TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS deliveries(mode TEXT,recipient TEXT,digest TEXT,created REAL,status TEXT, PRIMARY KEY(mode,recipient));
                CREATE TABLE IF NOT EXISTS audit(event TEXT NOT NULL,recipient TEXT NOT NULL,mode TEXT NOT NULL,created REAL NOT NULL);""")
            # executescript commits; begin again before key creation.
            c.execute("BEGIN IMMEDIATE")
            if not c.execute("SELECT 1 FROM secret").fetchone(): c.execute("INSERT INTO secret VALUES (?)",(secrets.token_hex(32),))
    @contextmanager
    def tx(self):
        c=sqlite3.connect(self.path,timeout=10)
        try:
            c.execute("BEGIN IMMEDIATE");yield c;c.commit()
        except BaseException: c.rollback();raise
        finally: c.close()
    def _hash(self,c,value):
        key=c.execute("SELECT key FROM secret").fetchone()[0]
        return hmac.new(bytes.fromhex(key),value.encode(),hashlib.sha256).hexdigest()
    def suppress(self,recipient):
        if not EMAIL.fullmatch(recipient): raise ValueError("Invalid recipient")
        with self.tx() as c: c.execute("INSERT OR IGNORE INTO suppression VALUES (?)",(self._hash(c,recipient.lower()),))
    def approve(self,candidate:Candidate,job:Job,draft:Draft,envelope:Envelope,mode:str,confirmation:str,*,recipient_expected_contact:bool):
        if mode not in ("mock","gmail") or confirmation!=f"APPROVE {mode} {envelope.digest()}" or not recipient_expected_contact:
            raise ValueError("Explicit approval for permitted recipient and exact message required")
        if not validate(candidate,job,draft) or (envelope.subject,envelope.body)!=(draft.subject,draft.body):
            raise ValueError("Envelope does not match validated draft")
        token=secrets.token_urlsafe(32)
        with self.tx() as c:
            recipient=self._hash(c,envelope.recipient.lower())
            if c.execute("SELECT 1 FROM suppression WHERE recipient=?",(recipient,)).fetchone(): raise ValueError("Recipient suppressed")
            c.execute("INSERT INTO approvals VALUES (?,?,?,?,?,?)",(self._hash(c,token),self._hash(c,envelope.digest()),recipient,mode,time.time()+600,"approved"))
            c.execute("INSERT INTO audit VALUES (?,?,?,?)",("approved",recipient,mode,time.time()))
        return token
    def dispatch(self,envelope,token,transport):
        mode=transport.mode
        if mode not in ("mock","gmail"): raise ValueError("Unknown transport")
        with self.tx() as c:
            key=self._hash(c,token); recipient=self._hash(c,envelope.recipient.lower()); digest=self._hash(c,envelope.digest())
            row=c.execute("SELECT digest,recipient,mode,expires,status FROM approvals WHERE token=?",(key,)).fetchone()
            if not row or row[:3]!=(digest,recipient,mode) or row[3]<time.time() or row[4]!="approved": raise ValueError("Invalid, expired, altered or consumed approval")
            if c.execute("SELECT 1 FROM suppression WHERE recipient=?",(recipient,)).fetchone(): raise ValueError("Recipient suppressed")
            if c.execute("SELECT 1 FROM deliveries WHERE mode=? AND recipient=?",(mode,recipient)).fetchone(): raise ValueError("Recipient already contacted or outcome uncertain")
            if mode=="gmail" and c.execute("SELECT 1 FROM deliveries WHERE mode='gmail' AND created>?",(time.time()-60,)).fetchone(): raise ValueError("Wait at least one minute between real sends")
            c.execute("UPDATE approvals SET status='consumed' WHERE token=?",(key,))
            c.execute("INSERT INTO deliveries VALUES (?,?,?,?,?)",(mode,recipient,digest,time.time(),"in_flight"))
            c.execute("INSERT INTO audit VALUES (?,?,?,?)",("reserved",recipient,mode,time.time()))
        # An interruption after reservation is intentionally never automatically retried.
        status="unknown"
        try:
            result=transport.send(envelope)
            if not result: raise RuntimeError("Unknown delivery outcome")
            status="mock_sent" if mode=="mock" else "sent"
        finally:
            with self.tx() as c:
                c.execute("UPDATE deliveries SET status=? WHERE mode=? AND recipient=?",(status,mode,recipient))
                c.execute("INSERT INTO audit VALUES (?,?,?,?)",(status,recipient,mode,time.time()))
        return status
