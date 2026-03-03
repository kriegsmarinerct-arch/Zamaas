"""Servicio de Automatizacion"""
from datetime import datetime, timedelta
from app.db.json_db import db
from app.core.config import settings
from app.services.notification_service import notification_service

class AutomationService:
    async def run_automation_cycle(self):
        await self._check_auto_cancellation()
        await self._check_reminders()
    
    async def _check_auto_cancellation(self):
        orders = await db.get_orders()
        cutoff_time = datetime.now() - timedelta(hours=settings.AUTO_CANCEL_HOURS)
        
        for order in orders:
            if order.get("estado") == "pendiente_comprobante":
                created_at = datetime.fromisoformat(order.get("created_at", ""))
                if created_at < cutoff_time:
                    await db.update_order(order["id"], {
                        "estado": "cancelado",
                        "cancel_reason": "No se recibio comprobante",
                        "cancelled_at": datetime.now().isoformat()
                    })
                    await notification_service.create_notification(
                        user_id=order["user_id"],
                        title="Pedido Cancelado",
                        message="Tu pedido fue cancelado por no recibir el comprobante.",
                        type="order_update",
                        related_id=order["id"]
                    )
    
    async def _check_reminders(self):
        orders = await db.get_orders()
        reminder_time = datetime.now() - timedelta(hours=settings.REMINDER_HOURS)
        
        for order in orders:
            if order.get("estado") == "pendiente_comprobante":
                created_at = datetime.fromisoformat(order.get("created_at", ""))
                last_reminder = order.get("last_reminder_sent")
                
                if created_at < reminder_time and not last_reminder:
                    await notification_service.create_notification(
                        user_id=order["user_id"],
                        title="Recordatorio: Sube tu Comprobante",
                        message=f"Tu pedido sera cancelado en {settings.AUTO_CANCEL_HOURS - settings.REMINDER_HOURS} horas.",
                        type="order_update",
                        link=f"/orders/{order['id']}",
                        related_id=order["id"]
                    )
                    await db.update_order(order["id"], {"last_reminder_sent": datetime.now().isoformat()})
    
    async def calculate_estimated_delivery(self, order_created_at: str) -> str:
        created = datetime.fromisoformat(order_created_at)
        estimated = created + timedelta(days=7)
        return estimated.isoformat()

automation_service = AutomationService()
