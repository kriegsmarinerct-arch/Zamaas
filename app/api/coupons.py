"""API Routes - Cupones"""
from fastapi import APIRouter, HTTPException, Depends
from typing import List
from datetime import datetime

from app.schemas.coupon import CouponCreate, CouponValidateRequest
from app.api.auth import get_current_admin, get_current_user
from app.db.json_db import db
from app.core.security import generate_uuid

router = APIRouter(prefix="/coupons", tags=["Cupones"])

@router.get("/")
async def list_coupons(current_user: dict = Depends(get_current_admin)):
    return await db.get_coupons()

@router.post("/")
async def create_coupon(coupon_data: CouponCreate, current_user: dict = Depends(get_current_admin)):
    existing = await db.get_coupon_by_code(coupon_data.code)
    if existing:
        raise HTTPException(status_code=400, detail="Codigo ya existe")
    
    coupon = {
        "id": generate_uuid(),
        "code": coupon_data.code.upper(),
        "discount_percentage": coupon_data.discount_percentage,
        "description": coupon_data.description,
        "valid_from": coupon_data.valid_from,
        "valid_until": coupon_data.valid_until,
        "max_uses": coupon_data.max_uses,
        "is_active": coupon_data.is_active,
        "uses_count": 0,
        "created_by": current_user["id"]
    }
    
    return await db.create_coupon(coupon)

@router.post("/validate")
async def validate_coupon(data: CouponValidateRequest, current_user: dict = Depends(get_current_user)):
    coupon = await db.get_coupon_by_code(data.code)
    
    if not coupon:
        return {"valid": False, "message": "Cupon no encontrado", "discount_amount": 0, "final_total": data.order_total}
    
    if not coupon.get("is_active"):
        return {"valid": False, "message": "Cupon inactivo", "discount_amount": 0, "final_total": data.order_total}
    
    now = datetime.now()
    valid_from = datetime.fromisoformat(coupon["valid_from"])
    valid_until = datetime.fromisoformat(coupon["valid_until"])
    
    if now < valid_from:
        return {"valid": False, "message": "Cupon aun no valido", "discount_amount": 0, "final_total": data.order_total}
    
    if now > valid_until:
        return {"valid": False, "message": "Cupon expirado", "discount_amount": 0, "final_total": data.order_total}
    
    discount_amount = data.order_total * (coupon["discount_percentage"] / 100)
    final_total = data.order_total - discount_amount
    
    return {
        "valid": True,
        "message": f"Descuento del {coupon['discount_percentage']}% aplicado",
        "discount_amount": round(discount_amount, 2),
        "final_total": round(final_total, 2)
    }

@router.delete("/{coupon_id}")
async def delete_coupon(coupon_id: str, current_user: dict = Depends(get_current_admin)):
    coupons = await db.get_coupons()
    for i, coupon in enumerate(coupons):
        if coupon["id"] == coupon_id:
            coupons.pop(i)
            await db._write_file("coupons.json", coupons)
            return {"message": "Cupon eliminado"}
    raise HTTPException(status_code=404, detail="Cupon no encontrado")
