"""Base de datos JSON"""
import json
import os
import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional
from pathlib import Path
import aiofiles

from app.core.config import settings

class JSONDatabase:
    def __init__(self):
        self.data_dir = Path(settings.DATA_DIR)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._lock = asyncio.Lock()
        self._init_files()
    
    def _init_files(self):
        files = {
            "users.json": [],
            "artworks.json": [],
            "orders.json": [],
            "invoices.json": [],
            "comments.json": [],
            "notifications.json": [],
            "coupons.json": [],
            "favorites.json": [],
            "api_tokens.json": {"apis": []},
            "security_log.json": [],
            "custom_orders.json": [],
            "admin_config.json": {
                "yape_number": settings.YAPE_NUMBER,
                "bcp_account": settings.BCP_ACCOUNT,
                "bcp_cci": settings.BCP_CCI,
                "admin_verified_users": []
            }
        }
        
        for filename, default_data in files.items():
            filepath = self.data_dir / filename
            if not filepath.exists():
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(default_data, f, ensure_ascii=False, indent=2)
    
    async def _read_file(self, filename: str) -> Any:
        filepath = self.data_dir / filename
        async with aiofiles.open(filepath, 'r', encoding='utf-8') as f:
            content = await f.read()
            return json.loads(content)
    
    async def _write_file(self, filename: str, data: Any):
        async with self._lock:
            filepath = self.data_dir / filename
            async with aiofiles.open(filepath, 'w', encoding='utf-8') as f:
                await f.write(json.dumps(data, ensure_ascii=False, indent=2))
    
    # USUARIOS
    async def get_users(self) -> List[Dict]:
        return await self._read_file("users.json")
    
    async def get_user_by_id(self, user_id: str) -> Optional[Dict]:
        users = await self.get_users()
        for user in users:
            if user.get("id") == user_id:
                return user
        return None
    
    async def get_user_by_email(self, email: str) -> Optional[Dict]:
        users = await self.get_users()
        email_lower = email.lower()
        for user in users:
            if user.get("email", "").lower() == email_lower:
                return user
        return None
    
    async def get_user_by_dni(self, dni: str) -> Optional[Dict]:
        users = await self.get_users()
        for user in users:
            if user.get("dni") == dni:
                return user
        return None
    
    async def create_user(self, user_data: Dict) -> Dict:
        users = await self.get_users()
        user_data["created_at"] = datetime.now().isoformat()
        user_data["updated_at"] = datetime.now().isoformat()
        users.append(user_data)
        await self._write_file("users.json", users)
        return user_data
    
    async def update_user(self, user_id: str, update_data: Dict) -> Optional[Dict]:
        users = await self.get_users()
        for i, user in enumerate(users):
            if user.get("id") == user_id:
                users[i].update(update_data)
                users[i]["updated_at"] = datetime.now().isoformat()
                await self._write_file("users.json", users)
                return users[i]
        return None
    
    # OBRAS
    async def get_artworks(self, active_only: bool = False) -> List[Dict]:
        artworks = await self._read_file("artworks.json")
        if active_only:
            return [a for a in artworks if a.get("is_active", True)]
        return artworks
    
    async def get_artwork_by_id(self, artwork_id: str) -> Optional[Dict]:
        artworks = await self.get_artworks()
        for artwork in artworks:
            if artwork.get("id") == artwork_id:
                return artwork
        return None
    
    async def create_artwork(self, artwork_data: Dict) -> Dict:
        artworks = await self.get_artworks()
        artwork_data["created_at"] = datetime.now().isoformat()
        artwork_data["updated_at"] = datetime.now().isoformat()
        artwork_data["likes_count"] = 0
        artwork_data["comments_count"] = 0
        artworks.append(artwork_data)
        await self._write_file("artworks.json", artworks)
        return artwork_data
    
    async def update_artwork(self, artwork_id: str, update_data: Dict) -> Optional[Dict]:
        artworks = await self.get_artworks()
        for i, artwork in enumerate(artworks):
            if artwork.get("id") == artwork_id:
                artworks[i].update(update_data)
                artworks[i]["updated_at"] = datetime.now().isoformat()
                await self._write_file("artworks.json", artworks)
                return artworks[i]
        return None
    
    async def delete_artwork(self, artwork_id: str) -> bool:
        artworks = await self.get_artworks()
        for i, artwork in enumerate(artworks):
            if artwork.get("id") == artwork_id:
                artworks.pop(i)
                await self._write_file("artworks.json", artworks)
                return True
        return False
    
    # ORDENES
    async def get_orders(self) -> List[Dict]:
        return await self._read_file("orders.json")
    
    async def get_order_by_id(self, order_id: str) -> Optional[Dict]:
        orders = await self.get_orders()
        for order in orders:
            if order.get("id") == order_id:
                return order
        return None
    
    async def get_orders_by_user(self, user_id: str) -> List[Dict]:
        orders = await self.get_orders()
        return [o for o in orders if o.get("user_id") == user_id]
    
    async def create_order(self, order_data: Dict) -> Dict:
        orders = await self.get_orders()
        order_data["created_at"] = datetime.now().isoformat()
        order_data["updated_at"] = datetime.now().isoformat()
        orders.append(order_data)
        await self._write_file("orders.json", orders)
        return order_data
    
    async def update_order(self, order_id: str, update_data: Dict) -> Optional[Dict]:
        orders = await self.get_orders()
        for i, order in enumerate(orders):
            if order.get("id") == order_id:
                orders[i].update(update_data)
                orders[i]["updated_at"] = datetime.now().isoformat()
                await self._write_file("orders.json", orders)
                return orders[i]
        return None
    
    # FACTURAS
    async def get_invoices(self) -> List[Dict]:
        return await self._read_file("invoices.json")
    
    async def get_invoice_by_number(self, invoice_number: str) -> Optional[Dict]:
        invoices = await self.get_invoices()
        for invoice in invoices:
            if invoice.get("invoice_number") == invoice_number:
                return invoice
        return None
    
    async def create_invoice(self, invoice_data: Dict) -> Dict:
        invoices = await self.get_invoices()
        invoice_data["created_at"] = datetime.now().isoformat()
        invoices.append(invoice_data)
        await self._write_file("invoices.json", invoices)
        return invoice_data
    
    async def get_next_invoice_correlative(self) -> int:
        invoices = await self.get_invoices()
        now = datetime.now()
        prefix = f"ZAC-{now.year}-{now.month:02d}-"
        
        max_num = 0
        for invoice in invoices:
            num = invoice.get("invoice_number", "")
            if num.startswith(prefix):
                try:
                    correlative = int(num.split("-")[-1])
                    max_num = max(max_num, correlative)
                except:
                    pass
        
        return max_num + 1
    
    # COMENTARIOS
    async def get_comments(self, artwork_id: str = None) -> List[Dict]:
        comments = await self._read_file("comments.json")
        if artwork_id:
            return [c for c in comments if c.get("artwork_id") == artwork_id]
        return comments
    
    async def create_comment(self, comment_data: Dict) -> Dict:
        comments = await self._read_file("comments.json")
        comment_data["created_at"] = datetime.now().isoformat()
        comments.append(comment_data)
        await self._write_file("comments.json", comments)
        await self._update_artwork_comment_count(comment_data["artwork_id"])
        return comment_data
    
    async def delete_comment(self, comment_id: str) -> bool:
        comments = await self._read_file("comments.json")
        for i, comment in enumerate(comments):
            if comment.get("id") == comment_id:
                artwork_id = comment.get("artwork_id")
                comments.pop(i)
                await self._write_file("comments.json", comments)
                await self._update_artwork_comment_count(artwork_id)
                return True
        return False
    
    async def _update_artwork_comment_count(self, artwork_id: str):
        comments = await self.get_comments(artwork_id)
        await self.update_artwork(artwork_id, {"comments_count": len(comments)})
    
    # NOTIFICACIONES
    async def get_notifications(self, user_id: str) -> List[Dict]:
        notifications = await self._read_file("notifications.json")
        return [n for n in notifications if n.get("user_id") == user_id]
    
    async def create_notification(self, notification_data: Dict) -> Dict:
        notifications = await self._read_file("notifications.json")
        notification_data["created_at"] = datetime.now().isoformat()
        notification_data["read"] = False
        notifications.append(notification_data)
        await self._write_file("notifications.json", notifications)
        return notification_data
    
    async def mark_notification_read(self, notification_id: str) -> bool:
        notifications = await self._read_file("notifications.json")
        for i, n in enumerate(notifications):
            if n.get("id") == notification_id:
                notifications[i]["read"] = True
                notifications[i]["read_at"] = datetime.now().isoformat()
                await self._write_file("notifications.json", notifications)
                return True
        return False
    
    # CUPONES
    async def get_coupons(self) -> List[Dict]:
        return await self._read_file("coupons.json")
    
    async def get_coupon_by_code(self, code: str) -> Optional[Dict]:
        coupons = await self.get_coupons()
        code_upper = code.upper()
        for coupon in coupons:
            if coupon.get("code") == code_upper:
                return coupon
        return None
    
    async def create_coupon(self, coupon_data: Dict) -> Dict:
        coupons = await self.get_coupons()
        coupon_data["created_at"] = datetime.now().isoformat()
        coupons.append(coupon_data)
        await self._write_file("coupons.json", coupons)
        return coupon_data
    
    # FAVORITOS
    async def get_favorites(self, user_id: str) -> List[Dict]:
        favorites = await self._read_file("favorites.json")
        return [f for f in favorites if f.get("user_id") == user_id]
    
    async def add_favorite(self, favorite_data: Dict) -> Dict:
        favorites = await self._read_file("favorites.json")
        favorite_data["created_at"] = datetime.now().isoformat()
        favorites.append(favorite_data)
        await self._write_file("favorites.json", favorites)
        return favorite_data
    
    async def remove_favorite(self, user_id: str, artwork_id: str) -> bool:
        favorites = await self._read_file("favorites.json")
        for i, f in enumerate(favorites):
            if f.get("user_id") == user_id and f.get("artwork_id") == artwork_id:
                favorites.pop(i)
                await self._write_file("favorites.json", favorites)
                return True
        return False
    
    # TOKENS API
    async def get_api_tokens(self) -> Dict:
        return await self._read_file("api_tokens.json")
    
    async def update_api_tokens(self, data: Dict):
        await self._write_file("api_tokens.json", data)
    
    # LOG SEGURIDAD
    async def log_security_event(self, event: Dict):
        logs = await self._read_file("security_log.json")
        event["timestamp"] = datetime.now().isoformat()
        logs.append(event)
        await self._write_file("security_log.json", logs)
    
    async def get_security_logs(self) -> List[Dict]:
        return await self._read_file("security_log.json")
    
    # CONFIG ADMIN
    async def get_admin_config(self) -> Dict:
        return await self._read_file("admin_config.json")
    
    async def update_admin_config(self, config: Dict):
        current = await self.get_admin_config()
        current.update(config)
        current["updated_at"] = datetime.now().isoformat()
        await self._write_file("admin_config.json", current)
        return current
    
    # CUSTOM ORDERS
    async def get_custom_orders(self) -> List[Dict]:
        return await self._read_file("custom_orders.json")
    
    async def get_custom_order_by_id(self, order_id: str) -> Optional[Dict]:
        orders = await self.get_custom_orders()
        for order in orders:
            if order.get("id") == order_id:
                return order
        return None
    
    async def create_custom_order(self, order_data: Dict) -> Dict:
        orders = await self.get_custom_orders()
        order_data["created_at"] = datetime.now().isoformat()
        order_data["updated_at"] = datetime.now().isoformat()
        orders.append(order_data)
        await self._write_file("custom_orders.json", orders)
        return order_data
    
    async def update_custom_order(self, order_id: str, update_data: Dict) -> Optional[Dict]:
        orders = await self.get_custom_orders()
        for i, order in enumerate(orders):
            if order.get("id") == order_id:
                orders[i].update(update_data)
                orders[i]["updated_at"] = datetime.now().isoformat()
                await self._write_file("custom_orders.json", orders)
                return orders[i]
        return None

db = JSONDatabase()
