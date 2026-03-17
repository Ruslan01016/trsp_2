from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
import uuid
import time
from typing import Optional, Tuple
from fastapi import Request, HTTPException, Response
import re

# Секретный ключ для подписи (в реальном проекте хранить в .env!)
SECRET_KEY = "super-secret-key-for-signing-cookies-change-in-production"
serializer = URLSafeTimedSerializer(SECRET_KEY)

# --- Задание 5.2: Простая подпись ---
def create_signed_session_token(user_id: str) -> str:
    """Создает подписанный токен сессии"""
    return serializer.dumps(user_id)

def verify_signed_session_token(token: str) -> Optional[str]:
    """Проверяет подписанный токен и возвращает user_id"""
    try:
        user_id = serializer.loads(token, max_age=3600)  # 1 час
        return user_id
    except (BadSignature, SignatureExpired):
        return None

# --- Задание 5.3: Продвинутая сессия с временем активности ---
def create_advanced_session_token(user_id: str) -> str:
    """Создает токен с user_id и временной меткой"""
    timestamp = int(time.time())
    data = f"{user_id}.{timestamp}"
    signature = serializer.dumps(data)
    return f"{data}.{signature}"

def verify_advanced_session_token(token: str) -> Tuple[Optional[str], Optional[int]]:
    """
    Проверяет расширенный токен
    Возвращает (user_id, timestamp) или (None, None) при ошибке
    """
    try:
        # Разбираем токен (формат: user_id.timestamp.signature)
        parts = token.split('.')
        if len(parts) < 3:
            return None, None
        
        # Последняя часть - это подпись всего остального
        data = '.'.join(parts[:-1])
        signature = parts[-1]
        
        # Проверяем подпись
        verified_data = serializer.loads(signature)
        if verified_data != data:
            return None, None
        
        # Разбираем данные
        user_id, timestamp_str = data.split('.')
        if not is_valid_uuid(user_id):
            # Если не UUID, проверяем другие требования
            if len(user_id) < 8 or not re.match(r'^[a-zA-Z0-9]+$', user_id):
                return None, None
        
        timestamp = int(timestamp_str)
        return user_id, timestamp
        
    except (BadSignature, SignatureExpired, ValueError, AttributeError):
        return None, None

def is_valid_uuid(val: str) -> bool:
    """Проверяет, является ли строка валидным UUID"""
    try:
        uuid.UUID(val)
        return True
    except ValueError:
        return False

def should_refresh_session(last_activity: int, current_time: int) -> bool:
    """
    Определяет, нужно ли обновить сессию
    Возвращает True, если прошло от 3 до 5 минут
    """
    elapsed = current_time - last_activity
    # 3 минуты = 180 секунд, 5 минут = 300 секунд
    return 180 <= elapsed < 300

def is_session_expired(last_activity: int, current_time: int) -> bool:
    """Проверяет, истекла ли сессия (более 5 минут)"""
    return (current_time - last_activity) >= 300