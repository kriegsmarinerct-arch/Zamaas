"""API Routes - Notificaciones"""
from fastapi import APIRouter, Depends
from app.api.auth import get_current_user
from app.db.json_db import db

router = APIRouter(prefix="/notifications", tags=["Notificaciones"])

@router.get("/")
async def get_notifications(current_user: dict = Depends(get_current_user)):
    return await db.get_notifications(current_user["id"])

@router.get("/count")
async def get_notification_count(current_user: dict = Depends(get_current_user)):
    notifications = await db.get_notifications(current_user["id"])
    unread = len([n for n in notifications if not n.get("read")])
    return {"total": len(notifications), "unread": unread}

@router.post("/read")
async def mark_read(data: dict, current_user: dict = Depends(get_current_user)):
    if data.get("mark_all"):
        notifications = await db.get_notifications(current_user["id"])
        for n in notifications:
            if not n.get("read"):
                await db.mark_notification_read(n["id"])
    else:
        for notif_id in data.get("notification_ids", []):
            await db.mark_notification_read(notif_id)
    return {"message": "Notificaciones actualizadas"}
