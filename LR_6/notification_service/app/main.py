import os
from fastapi import FastAPI
from app.repositories.sqlite_repository import NotificationRepository
from app.services.notification_service import NotificationService
from app.api.routes import build_router
repo=NotificationRepository(os.getenv("NOTIFICATION_DATABASE_PATH","/data/notifications.db"))
app=FastAPI(title="Bank Notification Service",version="1.0.0")
app.include_router(build_router(NotificationService(repo),repo))
@app.get("/health",tags=["Служебное"])
def health(): return {"status":"healthy","service":"notification-service"}
