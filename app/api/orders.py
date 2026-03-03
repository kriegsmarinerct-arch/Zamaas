"""API Routes - Ordenes"""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from typing import Optional
import shutil
from pathlib import Path
from datetime import datetime

from app.schemas.order import OrderCreate, CustomOrderCreate, CustomOrderQuote, PrivateMessageCreate
from app.api.auth import get_current_user, get_current_admin
from app.db.json_db import db
from app.core.security import generate_uuid
from app.services.invoice_service import invoice_service
from app.services.notification_service import notification_service
from app.services.automation_service import automation_service

router = APIRouter(prefix="/orders", tags=["Ordenes"])
COMPROBANTES_DIR = Path("./uploads/comprobantes")
COMPROBANTES_DIR.mkdir(parents=True, exist_ok=True)

@router.get("/")
async def list_orders(status: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    if current_user.get("is_admin"):
        orders = await db.get_orders()
    else:
        orders = await db.get_orders_by_user(current_user["id"])
    
    if status:
        orders = [o for o in orders if o.get("estado") == status]
    
    orders.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return orders

@router.get("/{order_id}")
async def get_order(order_id: str, current_user: dict = Depends(get_current_user)):
    order = await db.get_order_by_id(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Orden no encontrada")
    if not current_user.get("is_admin") and order["user_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="No autorizado")
    return order

@router.post("/")
async def create_order(order_data: OrderCreate, current_user: dict = Depends(get_current_user)):
    artwork = await db.get_artwork_by_id(order_data.artwork_id)
    if not artwork:
        raise HTTPException(status_code=404, detail="Obra no encontrada")
    
    subtotal = artwork["precio"]
    igv = subtotal * 0.18
    total = subtotal + igv
    adelanto = total * 0.5
    
    descuento = 0
    if order_data.coupon_code:
        coupon = await db.get_coupon_by_code(order_data.coupon_code)
        if coupon and coupon.get("is_active"):
            descuento = total * (coupon["discount_percentage"] / 100)
            total -= descuento
            adelanto = total * 0.5
    
    order = {
        "id": generate_uuid(),
        "user_id": current_user["id"],
        "artwork_id": order_data.artwork_id,
        "artwork_titulo": artwork["titulo"],
        "artwork_imagen": artwork["imagen_url"],
        "email": order_data.email,
        "direccion_envio": order_data.direccion_envio,
        "metodo_pago": order_data.metodo_pago,
        "numero_referencia": order_data.numero_referencia,
        "subtotal": round(subtotal, 2),
        "igv": round(igv, 2),
        "total": round(total, 2),
        "adelanto_requerido": round(adelanto, 2),
        "saldo_pendiente": round(adelanto, 2),
        "descuento_aplicado": round(descuento, 2),
        "estado": "pendiente_comprobante",
        "estado_pago": "pendiente",
        "fecha_estimada_entrega": await automation_service.calculate_estimated_delivery(datetime.now().isoformat()),
        "mensajes": []
    }
    
    created = await db.create_order(order)
    await notification_service.notify_order_created(current_user["id"], order["id"], artwork["titulo"])
    await notification_service.notify_admin("Nuevo Pedido", f"{current_user.get('nombre_completo', 'Cliente')} ordeno '{artwork['titulo']}'", "order_update")
    
    return created

@router.post("/{order_id}/comprobante")
async def upload_comprobante(
    order_id: str,
    numero_operacion: str = Form(...),
    fecha_pago: str = Form(...),
    comprobante: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    order = await db.get_order_by_id(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Orden no encontrada")
    if order["user_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="No autorizado")
    
    contents = await comprobante.read()
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Archivo muy grande")
    
    file_ext = comprobante.filename.split(".")[-1]
    filename = f"comprobante_{order_id}_{generate_uuid()}.{file_ext}"
    filepath = COMPROBANTES_DIR / filename
    
    with open(filepath, "wb") as f:
        f.write(contents)
    
    updated = await db.update_order(order_id, {
        "comprobante_url": f"/uploads/comprobantes/{filename}",
        "numero_operacion": numero_operacion,
        "fecha_pago": fecha_pago,
        "estado": "pendiente_verificacion"
    })
    
    await notification_service.notify_admin("Comprobante Recibido", f"Nuevo comprobante para pedido {order_id[:8]}", "payment_approved")
    return updated

@router.post("/{order_id}/aprobar")
async def aprobar_comprobante(order_id: str, current_user: dict = Depends(get_current_admin)):
    order = await db.get_order_by_id(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Orden no encontrada")
    
    client = await db.get_user_by_id(order["user_id"])
    
    invoice_data = {
        "order_id": order_id,
        "client_dni": client["dni"] if client else "",
        "client_nombre": client["nombre_completo"] if client else order["email"],
        "client_direccion": order["direccion_envio"],
        "client_email": order["email"],
        "descripcion": f"Obra artistica: {order['artwork_titulo']}",
        "subtotal": order["subtotal"],
        "igv": order["igv"],
        "total": order["total"]
    }
    
    payment_data = {
        "method": order["metodo_pago"],
        "operation_number": order["numero_operacion"],
        "payment_date": order["fecha_pago"],
        "amount_paid": order["adelanto_requerido"]
    }
    
    invoice = await invoice_service.generate_invoice(invoice_data, payment_data)
    
    updated = await db.update_order(order_id, {
        "estado": "adelanto_confirmado",
        "estado_pago": "adelanto",
        "comprobante_verificado": True,
        "invoice_number": invoice["invoice_number"]
    })
    
    await notification_service.notify_comprobante_approved(order["user_id"], order_id, invoice["invoice_number"])
    return {"order": updated, "invoice": invoice}

@router.put("/{order_id}/estado")
async def update_estado(order_id: str, estado: str, current_user: dict = Depends(get_current_admin)):
    order = await db.get_order_by_id(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Orden no encontrada")
    
    updated = await db.update_order(order_id, {"estado": estado})
    return updated

# CUSTOM ORDERS
@router.post("/custom")
async def create_custom_order(order_data: CustomOrderCreate, current_user: dict = Depends(get_current_user)):
    custom_order = {
        "id": generate_uuid(),
        "user_id": current_user["id"],
        "descripcion": order_data.descripcion,
        "tipo_obra": order_data.tipo_obra,
        "tamano": order_data.tamano,
        "referencias_urls": order_data.referencias_urls,
        "estado": "pendiente",
        "precio_cotizado": None
    }
    
    result = await db.create_custom_order(custom_order)
    await notification_service.notify_admin("Pedido Personalizado", f"Nueva solicitud de {current_user.get('nombre_completo', 'Cliente')}", "order_update")
    return result

@router.get("/custom/admin")
async def list_custom_orders(current_user: dict = Depends(get_current_admin)):
    return await db.get_custom_orders()

@router.post("/custom/{custom_id}/cotizar")
async def quote_custom_order(custom_id: str, data: CustomOrderQuote, current_user: dict = Depends(get_current_admin)):
    order = await db.get_custom_order_by_id(custom_id)
    if not order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    
    updated = await db.update_custom_order(custom_id, {
        "precio_cotizado": data.precio,
        "admin_notas": data.notas,
        "estado": "cotizado"
    })
    
    await notification_service.create_notification(
        user_id=order["user_id"],
        title="Cotizacion Lista",
        message=f"Tu pedido personalizado ha sido cotizado en S/ {data.precio:.2f}",
        type="order_update"
    )
    
    return updated
