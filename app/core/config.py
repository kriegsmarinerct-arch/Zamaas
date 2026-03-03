"""Configuracion central del sistema"""
import os
from typing import List
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "secret-key-default")
    
    DATA_DIR: str = os.getenv("DATA_DIR", "./data")
    UPLOAD_DIR: str = "./uploads"
    
    # RENIEC API
    RENIEC_TOKENS: List[str] = [t.strip() for t in os.getenv("RENIEC_TOKENS", "").split(",") if t.strip()]
    RENIEC_API_URL: str = os.getenv("RENIEC_API_URL", "https://api.codart.cgrt.net/api/v1/consultas/reniec/dni")
    MAX_CONSULTAS_POR_TOKEN: int = int(os.getenv("MAX_CONSULTAS_POR_TOKEN", "150"))
    
    # Admin
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "admin@zamasartistic.com")
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "admin123")
    ADMIN_DNI: str = os.getenv("ADMIN_DNI", "12345678")
    
    # Pagos
    YAPE_NUMBER: str = os.getenv("YAPE_NUMBER", "999888777")
    BCP_ACCOUNT: str = os.getenv("BCP_ACCOUNT", "12345678901234")
    BCP_CCI: str = os.getenv("BCP_CCI", "00212345678901234567")
    
    # URLs
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "https://zamas-artistic.vercel.app")
    BACKEND_URL: str = os.getenv("BACKEND_URL", "https://zamas-api.onrender.com")
    
    # Empresa
    EMPRESA_RUC: str = os.getenv("EMPRESA_RUC", "12345678901")
    EMPRESA_RAZON_SOCIAL: str = os.getenv("EMPRESA_RAZON_SOCIAL", "ZAMAS ARTISTIC CORPORATION S.A.C.")
    EMPRESA_DIRECCION: str = os.getenv("EMPRESA_DIRECCION", "Av. Principal 123, Lima, Peru")
    
    # Automatizacion
    AUTO_CANCEL_HOURS: int = int(os.getenv("AUTO_CANCEL_HOURS", "24"))
    REMINDER_HOURS: int = int(os.getenv("REMINDER_HOURS", "12"))
    
    # JWT
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    
    class Config:
        env_file = ".env"

settings = Settings()
