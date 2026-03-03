"""API Routes - Favoritos"""
from fastapi import APIRouter, HTTPException, Depends
from app.api.auth import get_current_user
from app.db.json_db import db
from app.core.security import generate_uuid

router = APIRouter(prefix="/favorites", tags=["Favoritos"])

@router.get("/")
async def get_favorites(current_user: dict = Depends(get_current_user)):
    favorites = await db.get_favorites(current_user["id"])
    enriched = []
    for fav in favorites:
        artwork = await db.get_artwork_by_id(fav["artwork_id"])
        if artwork:
            enriched.append({**fav, "artwork": artwork})
    return enriched

@router.post("/{artwork_id}")
async def add_favorite(artwork_id: str, current_user: dict = Depends(get_current_user)):
    artwork = await db.get_artwork_by_id(artwork_id)
    if not artwork:
        raise HTTPException(status_code=404, detail="Obra no encontrada")
    
    favorites = await db.get_favorites(current_user["id"])
    for fav in favorites:
        if fav["artwork_id"] == artwork_id:
            raise HTTPException(status_code=400, detail="Ya en favoritos")
    
    favorite_data = {
        "id": generate_uuid(),
        "user_id": current_user["id"],
        "artwork_id": artwork_id,
        "artwork_titulo": artwork["titulo"]
    }
    
    return await db.add_favorite(favorite_data)

@router.delete("/{artwork_id}")
async def remove_favorite(artwork_id: str, current_user: dict = Depends(get_current_user)):
    success = await db.remove_favorite(current_user["id"], artwork_id)
    if not success:
        raise HTTPException(status_code=404, detail="No en favoritos")
    return {"message": "Eliminado de favoritos"}
