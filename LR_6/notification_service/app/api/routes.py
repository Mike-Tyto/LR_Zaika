from fastapi import APIRouter,HTTPException
from app.schemas.event import EventIn
def build_router(service,repo):
    r=APIRouter(tags=["Уведомления"])
    @r.post("/events",status_code=201)
    def event(p:EventIn): return service.process(p.model_dump(mode="json"))
    @r.get("/notifications")
    def notifications(department:str|None=None,recipient:str|None=None): return repo.get_all(department,recipient)
    @r.post("/notifications/{nid}/read")
    def read(nid:int):
        x=repo.mark_read(nid)
        if not x: raise HTTPException(404,"Уведомление не найдено")
        return x
    return r
