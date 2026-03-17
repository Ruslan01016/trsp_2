from typing import Dict, Optional
import uuid

# --- База данных пользователей (в памяти) ---
# Добавляем пользователя "Басиев Руслан" и оставляем одного тестового
users_db = {
    # Главный пользователь - Руслан
    "ruslan": {
        "id": str(uuid.uuid4()),
        "username": "ruslan",
        "password": "ruslan123",  # В реальном проекте хранить хеш!
        "name": "Басиев Руслан",  # <--- ПОЛНОЕ ИМЯ
        "email": "ruslan.basiev@example.com" # <--- ЕГО ПОЧТА
    },
    # Оставляем одного тестового пользователя для примера
    "alice": {
        "id": str(uuid.uuid4()),
        "username": "alice",
        "password": "alice123",
        "name": "Алиса Смирнова",
        "email": "alice@example.com"
    }
}

# --- Товары для задания 3.2 ---
# Можно сделать товары более "руслановскими" или оставить как есть
# Я немного обновил названия для примера
products_db = [
    {"product_id": 123, "name": "Смартфон X100", "category": "Electronics", "price": 599.99},
    {"product_id": 456, "name": "Чехол-книжка", "category": "Accessories", "price": 19.99},
    {"product_id": 789, "name": "Флагманский смартфон Pro", "category": "Electronics", "price": 1299.99},
    {"product_id": 101, "name": "Беспроводные наушники", "category": "Accessories", "price": 99.99},
    {"product_id": 202, "name": "Умные часы Fitness", "category": "Electronics", "price": 299.99}
]

# --- Функции для работы с пользователями (без изменений) ---
def get_user_by_username(username: str) -> Optional[Dict]:
    """Получить пользователя по имени"""
    return users_db.get(username)

def validate_user_credentials(username: str, password: str) -> Optional[Dict]:
    """Проверить учетные данные пользователя"""
    user = get_user_by_username(username)
    if user and user["password"] == password:
        return user
    return None