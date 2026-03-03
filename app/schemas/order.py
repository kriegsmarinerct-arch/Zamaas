"""Schemas de Ordenes"""
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List

class OrderCreate(BaseModel):
    artwork_id: str
    email: EmailStr
    direccion_envio: str = Field(..., min_length=10)
    metodo_pago: str = Field(..., pattern="^(yape|bcp)$")
    numero_referencia: Optional[str] = None
    coupon_code: Optional[str] = None

class OrderResponse(BaseModel):
    id: str
    user_id: str
    artwork_id: str
    email: str
    direccion_envio: str
    metodo_pago: str
    subtotal: float
    igv: float
    total: float
    adelanto_requerido: float
    saldo_pendiente: float
    estado: str
    estado_pago: str
    created_at: str

class PrivateMessageCreate(BaseModel):
    contenido: str = Field(..., min_length=1, max_length=2000)
    adjunto_url: Optional[str] = None

class CustomOrderCreate(BaseModel):
    descripcion: str = Field(..., min_length=10)
    tipo_obra: str
    tamano: Optional[str] = None
    referencias_urls: List[str] = []

class CustomOrderQuote(BaseModel):
    precio: float
    notas: Optional[str] = None
