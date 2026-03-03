"""Schemas de Facturas"""
from pydantic import BaseModel
from typing import Optional

class InvoiceClient(BaseModel):
    dni: str
    nombre_completo: str
    direccion: str
    email: str

class InvoiceServiceDetails(BaseModel):
    descripcion: str
    precio_total: str
    subtotal: str
    igv: str

class InvoicePayment(BaseModel):
    method: str
    operation_number: str
    payment_date: str
    amount_paid: str

class InvoiceResponse(BaseModel):
    invoice_number: str
    uuid: str
    short_code: str
    hash_sha256: str
    verification_url: str
    client: InvoiceClient
    service_details: InvoiceServiceDetails
    payment: InvoicePayment
    financial_status: str
    issued_at: str

class InvoiceVerificationResponse(BaseModel):
    valid: bool
    message: str
    invoice: Optional[InvoiceResponse] = None
    integrity_check: bool = False
