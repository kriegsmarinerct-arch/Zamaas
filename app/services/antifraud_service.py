"""Servicio Antifraude"""
from datetime import datetime, timedelta
from app.db.json_db import db

class AntifraudService:
    async def check_registration(self, dni: str, ip: str, email: str) -> dict:
        alerts = []
        risk_score = 0
        
        existing_user = await db.get_user_by_dni(dni)
        if existing_user:
            alerts.append({"type": "duplicate_dni", "message": "DNI ya registrado", "severity": "high"})
            risk_score += 50
        
        existing_email = await db.get_user_by_email(email)
        if existing_email:
            alerts.append({"type": "duplicate_email", "message": "Email ya registrado", "severity": "medium"})
            risk_score += 30
        
        security_logs = await db.get_security_logs()
        ip_registrations = [log for log in security_logs if log.get("ip") == ip and log.get("action") == "registration_attempt"]
        
        if len(ip_registrations) > 3:
            alerts.append({"type": "multiple_ip_registrations", "message": "Multiples registros desde misma IP", "severity": "medium"})
            risk_score += 25
        
        failed_attempts = [log for log in ip_registrations if not log.get("success", False)]
        if len(failed_attempts) > 5:
            alerts.append({"type": "multiple_failed_attempts", "message": "Multiples intentos fallidos", "severity": "high"})
            risk_score += 40
        
        action = "allow"
        if risk_score >= 80:
            action = "block"
        elif risk_score >= 50:
            action = "review"
        elif risk_score >= 25:
            action = "captcha"
        
        return {"allowed": action != "block", "action": action, "risk_score": risk_score, "alerts": alerts}
    
    async def log_registration_attempt(self, dni: str, ip: str, email: str, success: bool, details: dict = None):
        event = {
            "action": "registration_attempt",
            "dni": dni,
            "ip": ip,
            "email": email,
            "success": success,
            "details": details or {}
        }
        await db.log_security_event(event)

antifraud_service = AntifraudService()
