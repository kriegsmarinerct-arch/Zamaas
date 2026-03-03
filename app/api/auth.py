"""API Routes - Autenticacion"""
from fastapi import APIRouter, HTTPException, Depends, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.schemas.user import UserCreate, UserLogin, DNIValidateRequest, Token
from app.core.security import validate_dni, create_access_token, verify_token, get_password_hash, verify_password, generate_uuid
from app.db.json_db import db
from app.services.reniec_service import reniec_service
from app.services.antifraud_service import antifraud_service

router = APIRouter(prefix="/auth", tags=["Autenticacion"])
security = HTTPBearer()

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token invalido")
    user = await db.get_user_by_id(payload.get("user_id"))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado")
    return user

async def get_current_admin(current_user: dict = Depends(get_current_user)):
    if not current_user.get("is_admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Se requieren permisos de admin")
    return current_user

@router.post("/validate-dni")
async def validate_dni_endpoint(request: DNIValidateRequest):
    if not validate_dni(request.dni):
        raise HTTPException(status_code=400, detail="DNI invalido")
    result = await reniec_service.consultar_dni(request.dni)
    return result

@router.post("/register")
async def register(user_data: UserCreate, request: Request):
    client_ip = request.client.host
    
    is_blocked = await antifraud_service.is_ip_blocked(client_ip) if hasattr(antifraud_service, 'is_ip_blocked') else False
    if is_blocked:
        raise HTTPException(status_code=403, detail="IP bloqueada")
    
    antifraud_check = await antifraud_service.check_registration(user_data.dni, client_ip, user_data.email)
    if not antifraud_check["allowed"]:
        await antifraud_service.log_registration_attempt(user_data.dni, client_ip, user_data.email, False, {"reason": "blocked"})
        raise HTTPException(status_code=403, detail="Registro bloqueado")
    
    if not validate_dni(user_data.dni):
        raise HTTPException(status_code=400, detail="DNI invalido")
    
    existing = await db.get_user_by_dni(user_data.dni)
    if existing:
        raise HTTPException(status_code=400, detail="DNI ya registrado")
    
    existing_email = await db.get_user_by_email(user_data.email)
    if existing_email:
        raise HTTPException(status_code=400, detail="Email ya registrado")
    
    user_id = generate_uuid()
    reniec_data = user_data.reniec_data
    
    new_user = {
        "id": user_id,
        "email": user_data.email.lower(),
        "password_hash": get_password_hash(user_data.password),
        "dni": user_data.dni,
        "nombres": reniec_data.nombres if reniec_data else "",
        "apellido_paterno": reniec_data.apellido_paterno if reniec_data else "",
        "apellido_materno": reniec_data.apellido_materno if reniec_data else "",
        "nombre_completo": reniec_data.nombre_completo if reniec_data else "",
        "telefono": user_data.telefono or "",
        "direccion": user_data.direccion or "",
        "distrito": reniec_data.distrito if reniec_data else "",
        "provincia": reniec_data.provincia if reniec_data else "",
        "departamento": reniec_data.departamento if reniec_data else "",
        "is_active": True,
        "is_admin": False,
        "is_verified": False,
        "identidad_verificada": True if reniec_data else False,
        "registration_ip": client_ip
    }
    
    await db.create_user(new_user)
    await antifraud_service.log_registration_attempt(user_data.dni, client_ip, user_data.email, True)
    
    access_token = create_access_token({"user_id": user_id})
    return {"access_token": access_token, "token_type": "bearer", "user": new_user}

@router.post("/login")
async def login(credentials: UserLogin, request: Request):
    user = await db.get_user_by_email(credentials.email)
    if not user or not verify_password(credentials.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    
    if not user.get("is_active"):
        raise HTTPException(status_code=403, detail="Cuenta desactivada")
    
    access_token = create_access_token({"user_id": user["id"]})
    return {"access_token": access_token, "token_type": "bearer", "user": user}

@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return current_user

@router.post("/admin/setup")
async def setup_admin():
    users = await db.get_users()
    for user in users:
        if user.get("is_admin"):
            return {"message": "Admin ya existe"}
    
    from app.core.config import settings
    admin_user = {
        "id": generate_uuid(),
        "email": settings.ADMIN_EMAIL,
        "password_hash": get_password_hash(settings.ADMIN_PASSWORD),
        "dni": settings.ADMIN_DNI,
        "nombres": "Administrador",
        "apellido_paterno": "Zamas",
        "apellido_materno": "Artistic",
        "nombre_completo": "Administrador Zamas Artistic",
        "is_active": True,
        "is_admin": True,
        "is_verified": True,
        "identidad_verificada": True
    }
    await db.create_user(admin_user)
    return {"message": "Admin creado"}
