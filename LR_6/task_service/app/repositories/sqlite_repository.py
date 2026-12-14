import sqlite3
from pathlib import Path
from threading import Lock

class TaskRepository:
    def __init__(self, path):
        self.path, self.lock = path, Lock()
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as c:
            c.execute('''CREATE TABLE IF NOT EXISTS tasks(
              id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, description TEXT NOT NULL,
              from_department TEXT NOT NULL, to_department TEXT NOT NULL, assignee TEXT, author TEXT NOT NULL,
              priority TEXT NOT NULL, status TEXT NOT NULL, deadline TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)''')
            c.execute('''CREATE TABLE IF NOT EXISTS comments(
              id INTEGER PRIMARY KEY AUTOINCREMENT, task_id INTEGER NOT NULL, author TEXT NOT NULL,
              text TEXT NOT NULL, created_at TEXT NOT NULL, FOREIGN KEY(task_id) REFERENCES tasks(id))''')
    def connect(self):
        c=sqlite3.connect(self.path, timeout=10); c.row_factory=sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON"); return c
    def add(self, data):
        with self.lock, self.connect() as c:
            keys=list(data); cur=c.execute(f"INSERT INTO tasks({','.join(keys)}) VALUES({','.join('?' for _ in keys)})",[data[k] for k in keys])
            return dict(c.execute("SELECT * FROM tasks WHERE id=?",(cur.lastrowid,)).fetchone())
    def get_by_id(self, task_id):
        with self.connect() as c:
            r=c.execute("SELECT * FROM tasks WHERE id=?",(task_id,)).fetchone()
            return dict(r) if r else None
    def get_all(self, filters):
        allowed={"from_department","to_department","status","priority","assignee"}
        pairs=[(k,v) for k,v in filters.items() if k in allowed and v is not None]
        sql="SELECT * FROM tasks"
        if pairs: sql += " WHERE " + " AND ".join(k+"=?" for k,v in pairs)
        sql += " ORDER BY created_at DESC"
        with self.connect() as c: return [dict(r) for r in c.execute(sql,[v for k,v in pairs])]
    def update(self, task_id, changes):
        if not changes: return self.get_by_id(task_id)
        with self.lock, self.connect() as c:
            c.execute("UPDATE tasks SET "+",".join(k+"=?" for k in changes)+" WHERE id=?",[ *changes.values(), task_id])
            r=c.execute("SELECT * FROM tasks WHERE id=?",(task_id,)).fetchone()
            return dict(r) if r else None
    def add_comment(self, task_id, author, text, created_at):
        with self.lock, self.connect() as c:
            cur=c.execute("INSERT INTO comments(task_id,author,text,created_at) VALUES(?,?,?,?)",(task_id,author,text,created_at))
            return dict(c.execute("SELECT * FROM comments WHERE id=?",(cur.lastrowid,)).fetchone())
    def comments(self, task_id):
        with self.connect() as c: return [dict(r) for r in c.execute("SELECT * FROM comments WHERE task_id=? ORDER BY id",(task_id,))]
