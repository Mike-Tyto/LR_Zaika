from fastapi import APIRouter, HTTPException, Query
from app.schemas.task import TaskCreate, TaskUpdate, StatusChange, CommentCreate
from app.services.task_service import now

def build_router(service, repo):
    r=APIRouter(prefix="/tasks",tags=["Задачи"])
    @r.post("",status_code=201)
    async def create_task(p:TaskCreate): return await service.create(p.model_dump(mode="json"))
    @r.get("")
    def list_tasks(from_department:str|None=None,to_department:str|None=None,status:str|None=None,priority:str|None=None,assignee:str|None=None):
        return repo.get_all(locals())
    @r.get("/{task_id}")
    def get_task(task_id:int):
        item=repo.get_by_id(task_id)
        if not item: raise HTTPException(404,"Задача не найдена")
        return item
    @r.patch("/{task_id}")
    def update_task(task_id:int,p:TaskUpdate):
        if not repo.get_by_id(task_id): raise HTTPException(404,"Задача не найдена")
        changes=p.model_dump(exclude_unset=True,mode="json")
        if "priority" in changes and changes["priority"] is not None: changes["priority"]=str(changes["priority"])
        changes["updated_at"]=now()
        return repo.update(task_id,changes)
    @r.post("/{task_id}/status")
    async def status(task_id:int,p:StatusChange):
        return await service.change_status(task_id,p.status.value,p.actor,p.comment)
    @r.post("/{task_id}/transfer")
    async def transfer(task_id:int,department:str=Query(min_length=1),actor:str=Query(min_length=1)):
        return await service.transfer(task_id,department,actor)
    @r.post("/{task_id}/comments",status_code=201)
    def add_comment(task_id:int,p:CommentCreate):
        if not repo.get_by_id(task_id): raise HTTPException(404,"Задача не найдена")
        return repo.add_comment(task_id,p.author,p.text,now())
    @r.get("/{task_id}/comments")
    def comments(task_id:int):
        if not repo.get_by_id(task_id): raise HTTPException(404,"Задача не найдена")
        return repo.comments(task_id)
    return r
