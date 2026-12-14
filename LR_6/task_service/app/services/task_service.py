from datetime import datetime, timezone
import logging, httpx
from fastapi import HTTPException

log=logging.getLogger(__name__)
TRANSITIONS={"new":{"in_progress"},"in_progress":{"on_review","rejected","new"},
             "on_review":{"done","rejected","new"},"done":set(),"rejected":set()}
def now(): return datetime.now(timezone.utc).isoformat()

class TaskService:
    def __init__(self, repo, notification_url, audit_url, timeout):
        self.repo=repo; self.urls=[notification_url.rstrip("/")+"/events",audit_url.rstrip("/")+"/events"]; self.timeout=timeout
    async def emit(self, event_type, task, actor, old=None, new=None, message=None):
        body={"event_type":event_type,"task_id":task["id"],"actor":actor,
              "recipient":task.get("assignee") or task["to_department"],"department":task["to_department"],
              "message":message or f"Задача #{task['id']}: {task['title']}",
              "old_value":old,"new_value":new,"timestamp":now()}
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            for url in self.urls:
                try:
                    r=await client.post(url,json=body); r.raise_for_status()
                except Exception: log.exception("Не удалось отправить событие в %s",url)
    async def create(self, data):
        stamp=now()
        data.update(status="new",created_at=stamp,updated_at=stamp)
        task=self.repo.add(data)
        await self.emit("task_created",task,task["author"],new=task)
        return task
    async def change_status(self, task_id, status, actor, comment):
        task=self.repo.get_by_id(task_id)
        if not task: raise HTTPException(404,"Задача не найдена")
        if status not in TRANSITIONS[task["status"]]: raise HTTPException(400,f"Недопустимый переход {task['status']} -> {status}")
        if status=="rejected" and not (comment and comment.strip()): raise HTTPException(422,"Для отклонения нужен комментарий")
        updated=self.repo.update(task_id,{"status":status,"updated_at":now()})
        if comment: self.repo.add_comment(task_id,actor,comment,now())
        await self.emit("status_changed",updated,actor,old=task["status"],new=status)
        return updated
    async def transfer(self, task_id, department, actor):
        task=self.repo.get_by_id(task_id)
        if not task: raise HTTPException(404,"Задача не найдена")
        if task["status"] in ("done","rejected"): raise HTTPException(400,"Завершенную задачу нельзя передать")
        updated=self.repo.update(task_id,{"to_department":department,"assignee":None,"status":"new","updated_at":now()})
        await self.emit("status_changed",updated,actor,old={"department":task["to_department"],"status":task["status"]},
                        new={"department":department,"status":"new"},message=f"Задача #{task_id} передана в отдел {department}")
        return updated
