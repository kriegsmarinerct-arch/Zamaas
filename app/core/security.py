"""Sistema de seguridad"""
import re
import hashlib
import hmac
import base64
import secrets
import uuid
from datetime import datetime, timedelta
from typing import Optional
from passlib.context import CryptContext
from jose import JWTError, jwt

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def verify_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError:
        return None

def validate_dni(dni: str) -> bool:
    return bool(re.match(r'^\d{8}$', dni))

def validate_email(email: str) -> bool:
    return bool(re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email))

def validate_phone(phone: str) -> bool:
    return bool(re.match(r'^9\d{8}$', phone))

def generate_uuid() -> str:
    return str(uuid.uuid4())

def generate_short_code(length: int = 8) -> str:
    return secrets.token_urlsafe(length)[:length].upper()

def generate_hash_sha256(data: str) -> str:
    return hashlib.sha256(data.encode()).hexdigest()

def generate_invoice_hash(invoice_number: str, dni: str, total: str, fecha: str) -> str:
    data = f"{invoice_number}|{dni}|{total}|{fecha}|{settings.SECRET_KEY}"
    return generate_hash_sha256(data)

def sanitize_input(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r'[<>{}/\\]', '', text)
    return text.strip()[:500]

def generate_invoice_number(correlativo: int) -> str:
    now = datetime.now()
    return f"ZAC-{now.year}-{now.month:02d}-{correlativo:06d}"

def verify_invoice_integrity(invoice_data: dict) -> bool:
    try:
        expected = generate_invoice_hash(
            invoice_data["invoice_number"],
            invoice_data["client"]["dni"],
            str(invoice_data["service_details"]["precio_total"]),
            invoice_data["issued_at"]
        )
        return hmac.compare_digest(expected, invoice_data.get("hash_sha256", ""))
    except:
        return False
