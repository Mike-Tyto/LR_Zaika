import sqlite3
from pathlib import Path
from threading import Lock
class NotificationRepository:
    def __init__(self,path):
        self.path=path; self.lock=Lock(); Path(path).parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as c:
            c.execute('''CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER,recipient TEXT,department TEXT,text TEXT,event_type TEXT,is_read INTEGER DEFAULT 0,created_at TEXT)''')
    def connect(self):
        c=sqlite3.connect(self.path,timeout=10); c.row_factory=sqlite3.Row; return c
    def add(self,e):
        with self.lock,self.connect() as c:
            cur=c.execute("INSERT INTO notifications(task_id,recipient,department,text,event_type,created_at) VALUES(?,?,?,?,?,?)",
            (e["task_id"],e["recipient"],e["department"],e["message"],e["event_type"],e["timestamp"]))
            return dict(c.execute("SELECT * FROM notifications WHERE id=?",(cur.lastrowid,)).fetchone())
    def get_all(self,department=None,recipient=None):
        clauses=[]; vals=[]
        if department: clauses.append("department=?"); vals.append(department)
        if recipient: clauses.append("recipient=?"); vals.append(recipient)
        sql="SELECT * FROM notifications"+((" WHERE "+" AND ".join(clauses)) if clauses else "")+" ORDER BY id DESC"
        with self.connect() as c: return [dict(x) for x in c.execute(sql,vals)]
    def mark_read(self,nid):
        with self.lock,self.connect() as c:
            c.execute("UPDATE notifications SET is_read=1 WHERE id=?",(nid,))
            row=c.execute("SELECT * FROM notifications WHERE id=?",(nid,)).fetchone()
            return dict(row) if row else None
