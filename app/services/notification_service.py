"""Servicio de Notificaciones"""
from app.db.json_db import db
from app.core.security import generate_uuid

class NotificationService:
    async def create_notification(self, user_id: str, title: str, message: str, type: str, link: str = None, related_id: str = None):
        notification = {
            "id": generate_uuid(),
            "user_id": user_id,
            "title": title,
            "message": message,
            "type": type,
            "link": link,
            "related_id": related_id,
            "read": False,
            "read_at": None
        }
        return await db.create_notification(notification)
    
    async def notify_order_created(self, user_id: str, order_id: str, artwork_titulo: str):
        return await self.create_notification(
            user_id=user_id,
            title="Pedido Recibido",
            message=f"Tu pedido de '{artwork_titulo}' ha sido registrado. Sube tu comprobante de pago.",
            type="order_update",
            link=f"/orders/{order_id}",
            related_id=order_id
        )
    
    async def notify_comprobante_approved(self, user_id: str, order_id: str, invoice_number: str):
        return await self.create_notification(
            user_id=user_id,
            title="Pago Confirmado",
            message=f"Tu adelanto ha sido confirmado. Factura: {invoice_number}",
            type="payment_approved",
            link=f"/invoices/{invoice_number}",
            related_id=order_id
        )
    
    async def notify_admin(self, title: str, message: str, type: str = "system"):
        users = await db.get_users()
        for user in users:
            if user.get("is_admin"):
                await self.create_notification(
                    user_id=user["id"],
                    title=title,
                    message=message,
                    type=type,
                    link="/admin/dashboard"
                )
                break

notification_service = NotificationService()
