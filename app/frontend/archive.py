"""Local Fieldwork archive. One row per distinct completed analysis."""
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import json
import sqlite3

def db_path():
    return Path.home()/".fieldwork_os"/"research.sqlite3"

def encode(data):
    return json.dumps(data, sort_keys=True, default=str)

def fingerprint(result):
    return "writer-v2-"+sha256(encode(result).encode()).hexdigest()

class Archive:
    def __init__(self,path=None):
        self.path=Path(path) if path else db_path()

    @contextmanager
    def connect(self):
        self.path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        with closing(sqlite3.connect(self.path,timeout=4)) as db, db:
            db.row_factory=sqlite3.Row
            db.execute("""CREATE TABLE IF NOT EXISTS sessions(
                id INTEGER PRIMARY KEY, fingerprint TEXT NOT NULL UNIQUE,
                created TEXT NOT NULL, question TEXT NOT NULL,
                payload TEXT NOT NULL, report TEXT, pdf BLOB)""")
            yield db

    def save(self,result,report=None,pdf=None):
        if not isinstance(result,dict) or not str(result.get("question") or "").strip():
            raise ValueError("Missing question")
        if not all(k in result for k in ("research","analysis","verification","plan")):
            raise ValueError("Incomplete pipeline result")
        if pdf is not None and (not report or not pdf.startswith(b"%PDF-")):
            raise ValueError("Missing report or invalid PDF")
        payload=encode(result)
        key="writer-v2-"+sha256(payload.encode()).hexdigest()
        with self.connect() as db:
            db.execute("""INSERT OR IGNORE INTO sessions(fingerprint,created,question,payload)
                VALUES(?,?,?,?)""",(key,datetime.now(timezone.utc).isoformat(),result["question"],payload))
            if report is not None:
                db.execute("""UPDATE sessions SET pdf=CASE
                    WHEN ? IS NOT NULL THEN ?
                    WHEN report=? THEN pdf ELSE NULL END, report=? WHERE fingerprint=?""",
                    (pdf,pdf,report,report,key))
            return db.execute("SELECT id FROM sessions WHERE fingerprint=?",(key,)).fetchone()[0]

    def entries(self,term="",page=0):
        with self.connect() as db:
            return list(db.execute("""SELECT id,created,question,report IS NOT NULL as ready
                FROM sessions WHERE instr(lower(question),lower(?))>0
                ORDER BY id DESC LIMIT 6 OFFSET ?""",(term.strip(),max(0,page)*5)))

    def load(self,row_id):
        with self.connect() as db:
            row=db.execute("SELECT * FROM sessions WHERE id=?",(row_id,)).fetchone()
        if row is None:
            raise ValueError("Unknown record")
        data=json.loads(row["payload"])
        if fingerprint(data)!=row["fingerprint"]:
            raise ValueError("Damaged record")
        return data,row["report"],row["pdf"]

    def backup(self,destination):
        target=Path(destination)
        target.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        target.touch(exist_ok=False)
        try:
            with self.connect() as source, closing(sqlite3.connect(target)) as copy:
                source.backup(copy)
                if copy.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
                    raise ValueError("Backup check failed")
        except Exception:
            target.unlink(missing_ok=True)
            raise
        return target
