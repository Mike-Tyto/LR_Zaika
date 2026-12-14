import os
from fastapi import FastAPI
from app.repositories.sqlite_repository import AuditRepository
from app.services.audit_service import AuditService
from app.api.routes import build_router
repo=AuditRepository(os.getenv("AUDIT_DATABASE_PATH","/data/audit.db"))
app=FastAPI(title="Bank Audit Service",version="1.0.0",description="Неизменяемый журнал действий")
app.include_router(build_router(AuditService(repo),repo))
@app.get("/health",tags=["Служебное"])
def health(): return {"status":"healthy","service":"audit-service"}
