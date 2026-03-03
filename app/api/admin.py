"""API Routes - Admin"""
from fastapi import APIRouter, Depends
from app.api.auth import get_current_admin
from app.db.json_db import db

router = APIRouter(prefix="/admin", tags=["Administracion"])

@router.get("/dashboard")
async def get_dashboard(current_user: dict = Depends(get_current_admin)):
    users = await db.get_users()
    artworks = await db.get_artworks()
    orders = await db.get_orders()
    invoices = await db.get_invoices()
    
    orders_by_status = {}
    for order in orders:
        status = order.get("estado", "desconocido")
        orders_by_status[status] = orders_by_status.get(status, 0) + 1
    
    total_sales = sum(
        float(inv["service_details"]["precio_total"])
        for inv in invoices
        if inv.get("financial_status") in ["adelanto_confirmado", "pagado"]
    )
    
    recent_orders = sorted(orders, key=lambda x: x.get("created_at", ""), reverse=True)[:10]
    
    return {
        "stats": {
            "total_users": len(users),
            "total_artworks": len(artworks),
            "total_orders": len(orders),
            "total_sales": round(total_sales, 2),
            "orders_by_status": orders_by_status
        },
        "recent_orders": recent_orders
    }

@router.get("/users")
async def list_users(current_user: dict = Depends(get_current_admin)):
    return await db.get_users()

@router.post("/users/{user_id}/verify")
async def verify_user(user_id: str, current_user: dict = Depends(get_current_admin)):
    from datetime import datetime
    return await db.update_user(user_id, {
        "is_verified": True,
        "verified_by": current_user["id"],
        "verified_at": datetime.now().isoformat()
    })

@router.get("/config")
async def get_config(current_user: dict = Depends(get_current_admin)):
    return await db.get_admin_config()

@router.put("/config")
async def update_config(data: dict, current_user: dict = Depends(get_current_admin)):
    return await db.update_admin_config(data)

@router.get("/security/logs")
async def get_security_logs(current_user: dict = Depends(get_current_admin)):
    logs = await db.get_security_logs()
    return logs[-100:]
