"""API Routes - Facturas"""
from fastapi import APIRouter, HTTPException
from app.services.invoice_service import invoice_service

router = APIRouter(prefix="/invoices", tags=["Facturas"])

@router.get("/verify/{invoice_number}")
async def verify_invoice(invoice_number: str):
    result = await invoice_service.verify_invoice(invoice_number)
    return result

@router.get("/{invoice_number}")
async def get_invoice(invoice_number: str):
    invoice = await invoice_service.verify_invoice(invoice_number)
    if not invoice["valid"]:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    return invoice["invoice"]
