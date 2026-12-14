import os
from fastapi import FastAPI
from app.repositories.sqlite_repository import TaskRepository
from app.services.task_service import TaskService
from app.api.routes import build_router
repo=TaskRepository(os.getenv("TASK_DATABASE_PATH","/data/tasks.db"))
service=TaskService(repo,os.getenv("NOTIFICATION_SERVICE_URL","http://notification-service:8002"),
                    os.getenv("AUDIT_SERVICE_URL","http://audit-service:8003"),float(os.getenv("EVENT_TIMEOUT_SECONDS","2")))
app=FastAPI(title="Bank Task Service",version="1.0.0",description="Управление задачами между отделами банка")
app.include_router(build_router(service,repo))
@app.get("/health",tags=["Служебное"])
def health(): return {"status":"healthy","service":"task-service"}
