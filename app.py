from fastapi import FastAPI, HTTPException, Request, Response, Header, Depends
from fastapi.responses import JSONResponse
import uvicorn
import time
from datetime import datetime
from typing import Optional, List

# Импорты из наших модулей
from models import UserCreate, LoginRequest, UserProfile, CommonHeaders
from database import products_db, validate_user_credentials, get_user_by_username, users_db
from auth import (
    create_signed_session_token, verify_signed_session_token,
    create_advanced_session_token, verify_advanced_session_token,
    should_refresh_session, is_session_expired
)

# Создаем приложение
app = FastAPI(
    title="Контрольная работа №2",
    description="Решения всех заданий",
    version="1.0.0"
)

# ==================== ЗАДАНИЕ 3.1 ====================
@app.post("/create_user", response_model=UserCreate)
async def create_user(user: UserCreate):
    """
    Создание пользователя с валидацией данных
    """
    # В реальном приложении здесь сохраняли бы в БД
    return user

# ==================== ЗАДАНИЕ 3.2 ====================
@app.get("/product/{product_id}")
async def get_product(product_id: int):
    """
    Получение товара по ID
    """
    for product in products_db:
        if product["product_id"] == product_id:
            return product
    
    raise HTTPException(status_code=404, detail="Товар не найден")

@app.get("/products/search")
async def search_products(
    keyword: str,
    category: Optional[str] = None,
    limit: int = 10
):
    """
    Поиск товаров по ключевому слову и категории
    """
    results = []
    
    for product in products_db:
        # Проверяем наличие ключевого слова в названии (регистронезависимо)
        if keyword.lower() in product["name"].lower():
            # Если категория указана, фильтруем по ней
            if category and product["category"].lower() != category.lower():
                continue
            results.append(product)
    
    # Ограничиваем количество результатов
    return results[:limit]

# ==================== ЗАДАНИЕ 5.1 (Простая cookie-аутентификация) ====================
@app.post("/login/simple")
async def login_simple(login_data: LoginRequest, response: Response):
    """
    Простой вход с установкой cookie
    """
    user = validate_user_credentials(login_data.username, login_data.password)
    
    if not user:
        raise HTTPException(status_code=401, detail="Неверные учетные данные")
    
    # Устанавливаем простую cookie (без подписи)
    response.set_cookie(
        key="session_token",
        value=user["id"],
        httponly=True,
        max_age=3600,  # 1 час
        secure=False,  # Для тестирования без HTTPS
        samesite="lax"
    )
    
    return {"message": "Успешный вход"}

@app.get("/user/simple")
async def get_user_simple(request: Request, response: Response):
    """
    Защищенный маршрут с простой cookie
    """
    session_token = request.cookies.get("session_token")
    
    if not session_token:
        response.status_code = 401
        return {"message": "Unauthorized"}
    
    # Ищем пользователя по ID
    for username, user_data in users_db.items():
        if user_data["id"] == session_token:
            return {
                "id": user_data["id"],
                "username": user_data["username"],
                "name": user_data["name"],
                "email": user_data["email"]
            }
    
    response.status_code = 401
    return {"message": "Unauthorized"}

# ==================== ЗАДАНИЕ 5.2 (Подписанная cookie) ====================
@app.post("/login/signed")
async def login_signed(login_data: LoginRequest, response: Response):
    """
    Вход с подписанной cookie
    """
    user = validate_user_credentials(login_data.username, login_data.password)
    
    if not user:
        raise HTTPException(status_code=401, detail="Неверные учетные данные")
    
    # Создаем подписанный токен
    token = create_signed_session_token(user["id"])
    
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        max_age=3600,
        secure=False,
        samesite="lax"
    )
    
    return {"message": "Успешный вход (с подписью)"}

@app.get("/user/signed")
async def get_user_signed(request: Request, response: Response):
    """
    Защищенный маршрут с проверкой подписи
    """
    token = request.cookies.get("session_token")
    
    if not token:
        response.status_code = 401
        return {"message": "Unauthorized"}
    
    # Проверяем подпись
    user_id = verify_signed_session_token(token)
    
    if not user_id:
        response.status_code = 401
        return {"message": "Invalid session"}
    
    # Ищем пользователя
    for username, user_data in users_db.items():
        if user_data["id"] == user_id:
            return {
                "id": user_data["id"],
                "username": user_data["username"],
                "name": user_data["name"],
                "email": user_data["email"]
            }
    
    response.status_code = 401
    return {"message": "User not found"}

# ==================== ЗАДАНИЕ 5.3 (Сессия с временем активности) ====================
# Хранилище последней активности (в реальном проекте использовать Redis)
last_activity_store = {}

@app.post("/login/advanced")
async def login_advanced(login_data: LoginRequest, response: Response):
    """
    Вход с расширенной сессией (с временем активности)
    """
    user = validate_user_credentials(login_data.username, login_data.password)
    
    if not user:
        raise HTTPException(status_code=401, detail="Неверные учетные данные")
    
    # Создаем расширенный токен
    token = create_advanced_session_token(user["id"])
    current_time = int(time.time())
    
    # Сохраняем время последней активности
    last_activity_store[user["id"]] = current_time
    
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        max_age=300,  # 5 минут
        secure=False,
        samesite="lax"
    )
    
    return {"message": "Успешный вход (расширенная сессия)"}

@app.get("/profile/advanced")
async def get_profile_advanced(request: Request, response: Response):
    """
    Защищенный профиль с проверкой времени активности
    """
    token = request.cookies.get("session_token")
    
    if not token:
        response.status_code = 401
        return {"message": "Session expired"}
    
    # Проверяем токен и получаем user_id и timestamp из токена
    user_id, token_timestamp = verify_advanced_session_token(token)
    
    if not user_id or not token_timestamp:
        response.status_code = 401
        return {"message": "Invalid session"}
    
    # Проверяем, истекла ли сессия по времени из токена
    current_time = int(time.time())
    
    if is_session_expired(token_timestamp, current_time):
        response.status_code = 401
        return {"message": "Session expired"}
    
    # Получаем время последней активности из хранилища
    last_activity = last_activity_store.get(user_id, token_timestamp)
    
    # Проверяем, нужно ли обновить сессию
    if should_refresh_session(last_activity, current_time):
        # Обновляем время в хранилище
        last_activity_store[user_id] = current_time
        
        # Создаем новый токен с обновленным временем
        new_token = create_advanced_session_token(user_id)
        
        response.set_cookie(
            key="session_token",
            value=new_token,
            httponly=True,
            max_age=300,
            secure=False,
            samesite="lax"
        )
    
    # Ищем пользователя
    for username, user_data in users_db.items():
        if user_data["id"] == user_id:
            return {
                "id": user_data["id"],
                "username": user_data["username"],
                "name": user_data["name"],
                "email": user_data["email"],
                "last_activity": datetime.fromtimestamp(last_activity_store.get(user_id, 0)).isoformat()
            }
    
    response.status_code = 401
    return {"message": "User not found"}

# ==================== ЗАДАНИЕ 5.4 (Работа с заголовками) ====================
@app.get("/headers")
async def get_headers(
    user_agent: Optional[str] = Header(None, alias="User-Agent"),
    accept_language: Optional[str] = Header(None, alias="Accept-Language")
):
    """
    Простой маршрут для получения заголовков (без Pydantic)
    """
    return {
        "User-Agent": user_agent,
        "Accept-Language": accept_language
    }

@app.get("/headers/advanced")
async def get_headers_advanced(headers: CommonHeaders = Depends()):
    """
    Маршрут с использованием Pydantic модели для заголовков
    """
    return {
        "User-Agent": headers.user_agent,
        "Accept-Language": headers.accept_language
    }

@app.get("/info")
async def get_info(
    request: Request,
    response: Response,
    headers: CommonHeaders = Depends()
):
    """
    Информационный маршрут с заголовками и временем сервера
    """
    # Добавляем заголовок с серверным временем
    current_time = datetime.now().isoformat()
    response.headers["X-Server-Time"] = current_time
    
    return {
        "message": "Добро пожаловать! Ваши заголовки успешно обработаны.",
        "headers": {
            "User-Agent": headers.user_agent,
            "Accept-Language": headers.accept_language
        }
    }

# ==================== Тестовый маршрут ====================
@app.get("/")
async def root():
    return {
        "message": "Контрольная работа №2",
        "endpoints": [
            "/create_user - POST (задание 3.1)",
            "/product/{id} - GET (задание 3.2)",
            "/products/search?keyword=... - GET (задание 3.2)",
            "/login/simple - POST (задание 5.1)",
            "/user/simple - GET (задание 5.1)",
            "/login/signed - POST (задание 5.2)",
            "/user/signed - GET (задание 5.2)",
            "/login/advanced - POST (задание 5.3)",
            "/profile/advanced - GET (задание 5.3)",
            "/headers - GET (задание 5.4)",
            "/headers/advanced - GET (задание 5.4 с Pydantic)",
            "/info - GET (задание 5.4 с X-Server-Time)"
        ]
    }

# Запуск приложения
if __name__ == "__main__":
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)