"""Schemas de Cupones"""
from pydantic import BaseModel, Field
from typing import Optional

class CouponCreate(BaseModel):
    code: str = Field(..., min_length=3, max_length=20)
    discount_percentage: float = Field(..., ge=1, le=100)
    description: str
    valid_from: str
    valid_until: str
    max_uses: Optional[int] = None
    is_active: bool = True
    auto_apply_first_purchase: bool = False
    min_purchases_for_frequent: Optional[int] = None

class CouponResponse(CouponCreate):
    id: str
    uses_count: int
    created_at: str

class CouponValidateRequest(BaseModel):
    code: str
    order_total: float
    user_id: str

class CouponValidateResponse(BaseModel):
    valid: bool
    message: str
    discount_amount: float = 0
    final_total: float = 0
