"""Schemas de Obras"""
from pydantic import BaseModel, Field
from typing import Optional, List

class ArtworkCreate(BaseModel):
    titulo: str = Field(..., min_length=1, max_length=200)
    descripcion: str = Field(..., min_length=1)
    precio: float = Field(..., gt=0)
    categoria: str
    etiquetas: List[str] = []
    imagen_url: str

class ArtworkUpdate(BaseModel):
    titulo: Optional[str] = None
    descripcion: Optional[str] = None
    precio: Optional[float] = None
    categoria: Optional[str] = None
    etiquetas: Optional[List[str]] = None
    is_active: Optional[bool] = None
    descuento_activo: Optional[bool] = None
    descuento_porcentaje: Optional[float] = None
    descuento_expira: Optional[str] = None
    precio_original: Optional[float] = None

class CommentCreate(BaseModel):
    contenido: str = Field(..., min_length=1, max_length=1000)
    calificacion: Optional[int] = Field(None, ge=1, le=5)

class CommentResponse(BaseModel):
    id: str
    artwork_id: str
    user_id: str
    contenido: str
    calificacion: Optional[int]
    is_admin_response: bool
    created_at: str
