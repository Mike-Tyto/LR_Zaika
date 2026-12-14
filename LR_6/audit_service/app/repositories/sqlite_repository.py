import sqlite3,json
from pathlib import Path
from threading import Lock
class AuditRepository:
    def __init__(self,path):
        self.path=path; self.lock=Lock(); Path(path).parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as c:
            c.execute('''CREATE TABLE IF NOT EXISTS audit_log(id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id INTEGER,action TEXT,actor TEXT,old_value TEXT,new_value TEXT,timestamp TEXT)''')
            c.execute("CREATE TRIGGER IF NOT EXISTS no_audit_update BEFORE UPDATE ON audit_log BEGIN SELECT RAISE(ABORT,'audit log is immutable'); END")
            c.execute("CREATE TRIGGER IF NOT EXISTS no_audit_delete BEFORE DELETE ON audit_log BEGIN SELECT RAISE(ABORT,'audit log is immutable'); END")
    def connect(self):
        c=sqlite3.connect(self.path,timeout=10); c.row_factory=sqlite3.Row; return c
    def add(self,e):
        with self.lock,self.connect() as c:
            cur=c.execute("INSERT INTO audit_log(task_id,action,actor,old_value,new_value,timestamp) VALUES(?,?,?,?,?,?)",
            (e["task_id"],e["event_type"],e["actor"],json.dumps(e.get("old_value"),ensure_ascii=False),
             json.dumps(e.get("new_value"),ensure_ascii=False),e["timestamp"]))
            row=dict(c.execute("SELECT * FROM audit_log WHERE id=?",(cur.lastrowid,)).fetchone())
            row["old_value"]=json.loads(row["old_value"]) if row["old_value"] else None
            row["new_value"]=json.loads(row["new_value"]) if row["new_value"] else None
            return row
    def get_all(self,task_id=None,actor=None):
        clauses=[]; vals=[]
        if task_id is not None: clauses.append("task_id=?"); vals.append(task_id)
        if actor: clauses.append("actor=?"); vals.append(actor)
        sql="SELECT * FROM audit_log"+((" WHERE "+" AND ".join(clauses)) if clauses else "")+" ORDER BY id DESC"
        with self.connect() as c: rows=[dict(x) for x in c.execute(sql,vals)]
        for x in rows:
            x["old_value"]=json.loads(x["old_value"]) if x["old_value"] else None
            x["new_value"]=json.loads(x["new_value"]) if x["new_value"] else None
        return rows
