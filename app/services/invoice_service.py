"""Servicio de Facturacion Electronica"""
import qrcode
import barcode
from barcode.writer import ImageWriter
from io import BytesIO
import base64
from datetime import datetime
from typing import Dict, Optional

from app.core.security import generate_uuid, generate_short_code, generate_invoice_hash, generate_invoice_number
from app.core.config import settings
from app.db.json_db import db

class InvoiceService:
    async def generate_invoice(self, order_data: Dict, payment_data: Dict) -> Dict:
        correlativo = await db.get_next_invoice_correlative()
        invoice_number = generate_invoice_number(correlativo)
        uuid_str = generate_uuid()
        short_code = generate_short_code(8)
        issued_at = datetime.now().isoformat()
        
        hash_sha256 = generate_invoice_hash(
            invoice_number,
            order_data["client_dni"],
            str(order_data["total"]),
            issued_at
        )
        
        verification_url = f"{settings.FRONTEND_URL}/verify/{invoice_number}"
        qr_base64 = await self._generate_qr(verification_url)
        barcode_base64 = await self._generate_barcode(invoice_number)
        
        invoice = {
            "invoice_number": invoice_number,
            "uuid": uuid_str,
            "short_code": short_code,
            "hash_sha256": hash_sha256,
            "verification_url": verification_url,
            "order_id": order_data["order_id"],
            "client": {
                "dni": order_data["client_dni"],
                "nombre_completo": order_data["client_nombre"],
                "direccion": order_data["client_direccion"],
                "email": order_data["client_email"]
            },
            "service_details": {
                "descripcion": order_data["descripcion"],
                "precio_total": str(order_data["total"]),
                "subtotal": str(order_data["subtotal"]),
                "igv": str(order_data["igv"])
            },
            "payment": {
                "method": payment_data["method"],
                "operation_number": payment_data["operation_number"],
                "payment_date": payment_data["payment_date"],
                "amount_paid": str(payment_data["amount_paid"])
            },
            "financial_status": "adelanto_confirmado",
            "issued_at": issued_at,
            "qr_code": qr_base64,
            "barcode": barcode_base64,
            "empresa": {
                "ruc": settings.EMPRESA_RUC,
                "razon_social": settings.EMPRESA_RAZON_SOCIAL,
                "direccion": settings.EMPRESA_DIRECCION
            },
            "created_at": issued_at
        }
        
        await db.create_invoice(invoice)
        return invoice
    
    async def _generate_qr(self, data: str) -> str:
        qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=10, border=4)
        qr.add_data(data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        img_base64 = base64.b64encode(buffer.read()).decode()
        return f"data:image/png;base64,{img_base64}"
    
    async def _generate_barcode(self, data: str) -> str:
        buffer = BytesIO()
        barcode_code = barcode.get_barcode_class('code128')
        barcode_instance = barcode_code(data, writer=ImageWriter())
        barcode_instance.write(buffer)
        buffer.seek(0)
        img_base64 = base64.b64encode(buffer.read()).decode()
        return f"data:image/png;base64,{img_base64}"
    
    async def verify_invoice(self, invoice_number: str) -> Dict:
        invoice = await db.get_invoice_by_number(invoice_number)
        
        if not invoice:
            return {"valid": False, "message": "Documento no encontrado", "integrity_check": False}
        
        expected_hash = generate_invoice_hash(
            invoice["invoice_number"],
            invoice["client"]["dni"],
            invoice["service_details"]["precio_total"],
            invoice["issued_at"]
        )
        
        integrity_valid = expected_hash == invoice.get("hash_sha256", "")
        
        return {
            "valid": True,
            "message": "Documento autentico" if integrity_valid else "Documento alterado",
            "integrity_check": integrity_valid,
            "invoice": invoice
        }

invoice_service = InvoiceService()
