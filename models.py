from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import Optional
import re

# --- Задание 3.1: Модель пользователя ---
class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=50, description="Имя пользователя")
    email: EmailStr = Field(..., description="Email должен быть корректным")
    age: Optional[int] = Field(None, ge=0, le=150, description="Возраст должен быть положительным")
    is_subscribed: Optional[bool] = False

# --- Задание 5.4: Модель для заголовков ---
class CommonHeaders(BaseModel):
    user_agent: str = Field(..., alias="User-Agent")
    accept_language: str = Field(..., alias="Accept-Language")
    
    @field_validator('accept_language')
    @classmethod
    def validate_accept_language(cls, v: str) -> str:
        # Простая валидация формата Accept-Language
        pattern = r'^([a-z]{2}(-[A-Z]{2})?)(;q=[0-9]\.[0-9])?(,([a-z]{2}(-[A-Z]{2})?)(;q=[0-9]\.[0-9])?)*$'
        if not re.match(pattern, v):
            raise ValueError('Неверный формат Accept-Language')
        return v

# --- Модель для входа (задания 5.1-5.3) ---
class LoginRequest(BaseModel):
    username: str
    password: str

# --- Модель для ответа с профилем ---
class UserProfile(BaseModel):
    id: str
    username: str
    name: str
    email: str