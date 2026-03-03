"""Schemas de Notificaciones"""
from pydantic import BaseModel
from typing import Optional

class NotificationCreate(BaseModel):
    user_id: str
    title: str
    message: str
    type: str
    link: Optional[str] = None
    related_id: Optional[str] = None

class NotificationResponse(BaseModel):
    id: str
    user_id: str
    title: str
    message: str
    type: str
    link: Optional[str]
    read: bool
    read_at: Optional[str]
    created_at: str
