"""API Routes - Obras"""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from typing import List, Optional
import shutil
from pathlib import Path

from app.schemas.artwork import ArtworkCreate, ArtworkUpdate, CommentCreate
from app.api.auth import get_current_user, get_current_admin
from app.db.json_db import db
from app.core.security import generate_uuid, sanitize_input
from app.services.notification_service import notification_service

router = APIRouter(prefix="/artworks", tags=["Obras"])
UPLOAD_DIR = Path("./uploads/artworks")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@router.get("/")
async def list_artworks(category: Optional[str] = None, search: Optional[str] = None, active_only: bool = True):
    artworks = await db.get_artworks(active_only=active_only)
    
    if category:
        artworks = [a for a in artworks if a.get("categoria") == category]
    
    if search:
        search_lower = search.lower()
        artworks = [a for a in artworks if search_lower in a.get("titulo", "").lower() or search_lower in a.get("descripcion", "").lower()]
    
    artworks.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return artworks

@router.get("/{artwork_id}")
async def get_artwork(artwork_id: str):
    artwork = await db.get_artwork_by_id(artwork_id)
    if not artwork:
        raise HTTPException(status_code=404, detail="Obra no encontrada")
    return artwork

@router.post("/")
async def create_artwork(
    titulo: str = Form(...),
    descripcion: str = Form(...),
    precio: float = Form(...),
    categoria: str = Form(...),
    etiquetas: str = Form(""),
    imagen: UploadFile = File(...),
    current_user: dict = Depends(get_current_admin)
):
    allowed_types = ["image/jpeg", "image/png", "image/webp"]
    if imagen.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Tipo de imagen no permitido")
    
    file_ext = imagen.filename.split(".")[-1]
    filename = f"{generate_uuid()}.{file_ext}"
    filepath = UPLOAD_DIR / filename
    
    with open(filepath, "wb") as buffer:
        shutil.copyfileobj(imagen.file, buffer)
    
    try:
        from PIL import Image
        img = Image.open(filepath)
        max_size = (1200, 1200)
        img.thumbnail(max_size, Image.Resampling.LANCZOS)
        img.save(filepath, optimize=True, quality=85)
    except Exception as e:
        print(f"Error optimizando: {e}")
    
    etiquetas_list = [e.strip() for e in etiquetas.split(",") if e.strip()]
    
    artwork_data = {
        "id": generate_uuid(),
        "titulo": sanitize_input(titulo),
        "descripcion": sanitize_input(descripcion),
        "precio": precio,
        "categoria": categoria,
        "etiquetas": etiquetas_list,
        "imagen_url": f"/uploads/artworks/{filename}",
        "is_active": True,
        "created_by": current_user["id"]
    }
    
    return await db.create_artwork(artwork_data)

@router.put("/{artwork_id}")
async def update_artwork(artwork_id: str, update_data: ArtworkUpdate, current_user: dict = Depends(get_current_admin)):
    artwork = await db.get_artwork_by_id(artwork_id)
    if not artwork:
        raise HTTPException(status_code=404, detail="Obra no encontrada")
    
    update_dict = update_data.dict(exclude_unset=True)
    return await db.update_artwork(artwork_id, update_dict)

@router.delete("/{artwork_id}")
async def delete_artwork(artwork_id: str, current_user: dict = Depends(get_current_admin)):
    artwork = await db.get_artwork_by_id(artwork_id)
    if not artwork:
        raise HTTPException(status_code=404, detail="Obra no encontrada")
    
    try:
        imagen_path = Path(".") / artwork["imagen_url"].lstrip("/")
        if imagen_path.exists():
            imagen_path.unlink()
    except:
        pass
    
    await db.delete_artwork(artwork_id)
    return {"message": "Obra eliminada"}

@router.get("/{artwork_id}/comments")
async def get_comments(artwork_id: str):
    return await db.get_comments(artwork_id)

@router.post("/{artwork_id}/comments")
async def create_comment(artwork_id: str, comment_data: CommentCreate, current_user: dict = Depends(get_current_user)):
    artwork = await db.get_artwork_by_id(artwork_id)
    if not artwork:
        raise HTTPException(status_code=404, detail="Obra no encontrada")
    
    comment = {
        "id": generate_uuid(),
        "artwork_id": artwork_id,
        "user_id": current_user["id"],
        "contenido": sanitize_input(comment_data.contenido),
        "calificacion": comment_data.calificacion,
        "is_admin_response": current_user.get("is_admin", False)
    }
    
    return await db.create_comment(comment)

@router.get("/categories/list")
async def get_categories():
    artworks = await db.get_artworks(active_only=True)
    categories = {}
    for artwork in artworks:
        cat = artwork.get("categoria", "Otros")
        categories[cat] = categories.get(cat, 0) + 1
    
    return [{"nombre": cat, "slug": cat.lower().replace(" ", "-"), "count": count} for cat, count in categories.items()]
