from fastapi import APIRouter
from app.schemas.event import EventIn
def build_router(service,repo):
    r=APIRouter(tags=["Аудит"])
    @r.post("/events",status_code=201)
    def event(p:EventIn): return service.record(p.model_dump(mode="json"))
    @r.get("/audit")
    def audit(task_id:int|None=None,actor:str|None=None): return repo.get_all(task_id,actor)
    return r
