"""Schemas de Usuario"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List

class ReniecData(BaseModel):
    dni: str
    nombres: str
    apellido_paterno: str
    apellido_materno: str
    nombre_completo: str
    fecha_nacimiento: Optional[str] = None
    genero: Optional[str] = None
    nacionalidad: Optional[str] = None
    direccion: Optional[str] = None
    distrito: Optional[str] = None
    provincia: Optional[str] = None
    departamento: Optional[str] = None

class UserBase(BaseModel):
    email: EmailStr
    dni: str = Field(..., min_length=8, max_length=8)
    nombres: str
    apellido_paterno: str
    apellido_materno: str
    nombre_completo: str
    telefono: Optional[str] = None
    direccion: Optional[str] = None

class UserCreate(BaseModel):
    dni: str = Field(..., min_length=8, max_length=8)
    email: EmailStr
    password: str = Field(..., min_length=6)
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    reniec_data: Optional[ReniecData] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    dni: str
    nombres: str
    apellido_paterno: str
    apellido_materno: str
    nombre_completo: str
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    is_active: bool
    is_admin: bool
    is_verified: bool
    identidad_verificada: bool
    profile_image: Optional[str] = None
    created_at: str
    updated_at: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class DNIValidateRequest(BaseModel):
    dni: str = Field(..., min_length=8, max_length=8)

class DNIValidateResponse(BaseModel):
    success: bool
    message: str
    data: Optional[ReniecData] = None
