"""Servicio RENIEC con rotacion de tokens"""
import httpx
from datetime import datetime
from typing import Dict, Optional
from app.core.config import settings
from app.db.json_db import db

class ReniecTokenManager:
    def __init__(self):
        self.tokens = settings.RENIEC_TOKENS
        self.max_consultas = settings.MAX_CONSULTAS_POR_TOKEN
        self.api_url = settings.RENIEC_API_URL
    
    async def get_active_token(self) -> Optional[Dict]:
        api_data = await db.get_api_tokens()
        await self._check_monthly_reset(api_data)
        
        best_token = None
        min_usage = float('inf')
        
        for api in api_data.get("apis", []):
            for token_info in api.get("tokens", []):
                if token_info.get("status") == "active" and token_info.get("used", 0) < self.max_consultas:
                    if token_info.get("used", 0) < min_usage:
                        min_usage = token_info.get("used", 0)
                        best_token = {
                            "api_name": api.get("name"),
                            "base_url": api.get("base_url", self.api_url),
                            "token": token_info.get("token"),
                            "used": token_info.get("used", 0),
                            "api_index": api_data["apis"].index(api),
                            "token_index": api["tokens"].index(token_info)
                        }
        
        # Si no hay tokens configurados, usar el de env
        if not best_token and self.tokens:
            return {
                "api_name": "RENIEC_DEFAULT",
                "base_url": self.api_url,
                "token": self.tokens[0],
                "used": 0,
                "api_index": -1,
                "token_index": -1
            }
        
        return best_token
    
    async def increment_token_usage(self, token_info: Dict):
        if token_info.get("api_index") == -1:
            return
        
        api_data = await db.get_api_tokens()
        api_idx = token_info["api_index"]
        token_idx = token_info["token_index"]
        
        if api_idx < len(api_data["apis"]):
            api = api_data["apis"][api_idx]
            if token_idx < len(api["tokens"]):
                api["tokens"][token_idx]["used"] = api["tokens"][token_idx].get("used", 0) + 1
                if api["tokens"][token_idx]["used"] >= self.max_consultas:
                    api["tokens"][token_idx]["status"] = "agotado"
                await db.update_api_tokens(api_data)
    
    async def _check_monthly_reset(self, api_data: Dict):
        now = datetime.now()
        reset_needed = False
        
        for api in api_data.get("apis", []):
            for token in api.get("tokens", []):
                last_reset = token.get("last_reset", "")
                if last_reset:
                    last_reset_date = datetime.fromisoformat(last_reset)
                    if now.month != last_reset_date.month or now.year != last_reset_date.year:
                        token["used"] = 0
                        token["status"] = "active"
                        token["last_reset"] = now.isoformat()
                        reset_needed = True
        
        if reset_needed:
            await db.update_api_tokens(api_data)

class ReniecService:
    def __init__(self):
        self.token_manager = ReniecTokenManager()
    
    async def consultar_dni(self, dni: str) -> Dict:
        if not dni or len(dni) != 8 or not dni.isdigit():
            return {"success": False, "message": "DNI invalido. Debe tener 8 digitos."}
        
        token_info = await self.token_manager.get_active_token()
        
        if not token_info:
            return {"success": False, "message": "Servicio temporalmente no disponible."}
        
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                headers = {"Authorization": f"Bearer {token_info['token']}"}
                response = await client.get(
                    f"{token_info['base_url']}/{dni}",
                    headers=headers
                )
                
                if response.status_code == 200:
                    data = response.json()
                    await self.token_manager.increment_token_usage(token_info)
                    
                    return {
                        "success": True,
                        "message": "Identidad verificada oficialmente",
                        "data": {
                            "dni": dni,
                            "nombres": data.get("nombres", ""),
                            "apellido_paterno": data.get("apellidoPaterno", ""),
                            "apellido_materno": data.get("apellidoMaterno", ""),
                            "nombre_completo": f"{data.get('nombres', '')} {data.get('apellidoPaterno', '')} {data.get('apellidoMaterno', '')}".strip(),
                            "fecha_nacimiento": data.get("fechaNacimiento"),
                            "genero": data.get("genero"),
                            "nacionalidad": "Peruana",
                            "direccion": data.get("direccion"),
                            "distrito": data.get("distrito"),
                            "provincia": data.get("provincia"),
                            "departamento": data.get("departamento")
                        }
                    }
                elif response.status_code == 404:
                    return {"success": False, "message": "DNI no encontrado en RENIEC"}
                else:
                    return {"success": False, "message": f"Error en consulta: {response.status_code}"}
        
        except httpx.TimeoutException:
            return {"success": False, "message": "Timeout en consulta RENIEC"}
        except Exception as e:
            return {"success": False, "message": f"Error de conexion: {str(e)}"}

reniec_service = ReniecService()
