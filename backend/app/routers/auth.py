"""
Роутер для авторизации пользователей.
"""

from typing import Optional                              # Опциональные поля Pydantic

from fastapi import APIRouter, HTTPException             # Роутер и HTTP-исключения
from pydantic import BaseModel                           # Базовый класс для запросов

from ..services import UserService                       # Сервис бизнес-логики пользователей


# Создаём роутер: все эндпоинты с префиксом /api/auth, тег "auth" для Swagger
router = APIRouter(prefix="/api/auth", tags=["auth"])


# ================================================================
# Pydantic-модели тела запроса
# ================================================================

class LoginRequest(BaseModel):
    """Тело запроса для входа в систему."""
    email: str                    # Email пользователя
    password: str                 # Пароль в открытом виде


class RegisterRequest(BaseModel):
    """Тело запроса для регистрации нового пользователя."""
    email: str                                       # Email
    password: str                                    # Пароль (мин. 4 символа — проверяется в UserService)
    last_name: str                                   # Фамилия
    first_name: str                                  # Имя
    is_teacher: bool = False                         # Роль: True — преподаватель, False — студент
    groupa: Optional[str] = None                     # Группа (обязательна для студентов)


# ================================================================
# ЭНДПОИНТЫ
# ================================================================

@router.post("/login")
async def login(request: LoginRequest):
    """
    Авторизация пользователя.

    - **email**: Email пользователя
    - **password**: Пароль

    Возвращает данные пользователя при успешном входе.
    """
    try:
        # Создаём сервис пользователей (открывает соединение с БД)
        user_service = UserService()

        # Проверяем email + пароль, получаем словарь с данными пользователя
        user = user_service.authenticate_user(request.email, request.password)

        # Возвращаем публичные поля пользователя (без password_hash)
        return {
            "id": user["id"],
            "email": user["email"],
            "last_name": user["last_name"],
            "first_name": user["first_name"],
            "is_teacher": user["is_teacher"],
            "groupa": user["groupa"],
            "created_at": user["created_at"]
        }
    except ValueError as e:
        # Неверный email/пароль → 401 Unauthorized
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        # Прочие ошибки → 500 Internal Server Error
        raise HTTPException(status_code=500, detail=f"Ошибка сервера: {str(e)}")


@router.post("/register")
async def register(request: RegisterRequest):
    """
    Регистрация нового пользователя.

    - **email**: Email пользователя
    - **password**: Пароль (минимум 4 символа)
    - **last_name**: Фамилия
    - **first_name**: Имя
    - **is_teacher**: True — преподаватель, False — студент
    - **groupa**: Группа студента (обязательно для студентов)

    Возвращает ID созданного пользователя.
    """
    try:
        # Создаём сервис пользователей
        user_service = UserService()

        # Регистрируем пользователя, получаем его ID
        user_id = user_service.register_user(
            email=request.email,
            password=request.password,
            last_name=request.last_name,
            first_name=request.first_name,
            is_teacher=request.is_teacher,
            groupa=request.groupa
        )

        # Возвращаем ID и сообщение об успехе
        return {"id": user_id, "message": "Пользователь успешно создан"}
    except ValueError as e:
        # Дубликат email или ошибка валидации Pydantic-модели → 400 Bad Request
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        # Прочие ошибки → 500
        raise HTTPException(status_code=500, detail=f"Ошибка сервера: {str(e)}")


@router.get("/students")
async def get_all_students():
    """Получение всех студентов."""
    try:
        # Получаем всех пользователей через сервис
        user_service = UserService()
        all_users = user_service.get_all_users()

        # Фильтруем только студентов (is_teacher хранится в индексе 5)
        students = [u for u in all_users if u[5] == 0]

        # Возвращаем компактную структуру по каждому студенту
        return [
            {
                "id": s[0],           # ID студента
                "email": s[1],        # Email
                "last_name": s[3],    # Фамилия
                "first_name": s[4],   # Имя
                "groupa": s[6]        # Группа
            }
            for s in students
        ]
    except Exception as e:
        # Любая ошибка → 500
        raise HTTPException(status_code=500, detail=f"Ошибка: {str(e)}")


@router.get("/me")
async def get_current_user(email: str):
    """
    Получение данных текущего пользователя по email.
    """
    try:
        # Ищем пользователя по email
        user_service = UserService()
        user = user_service.get_user_by_email(email)

        # Если не нашли — 404
        if not user:
            raise HTTPException(status_code=404, detail="Пользователь не найден")

        # Возвращаем публичные поля пользователя
        return {
            "id": user[0],
            "email": user[1],
            "last_name": user[3],
            "first_name": user[4],
            "is_teacher": bool(user[5]),   # Явно приводим к bool
            "groupa": user[6],
            "created_at": user[7]
        }
    except HTTPException:
        # Пробрасываем наши HTTP-исключения (404) без обёртки в 500
        raise
    except Exception as e:
        # Прочие ошибки → 500
        raise HTTPException(status_code=500, detail=f"Ошибка сервера: {str(e)}")


@router.get("/users/{user_id}")
async def get_user_by_id(user_id: int):
    """Получение пользователя по ID."""
    try:
        # Ищем пользователя по ID
        user_service = UserService()
        user = user_service.get_user_by_id(user_id)

        # Если не нашли — 404
        if not user:
            raise HTTPException(status_code=404, detail="Пользователь не найден")

        # Возвращаем публичные поля
        return {
            "id": user[0],
            "email": user[1],
            "last_name": user[3],
            "first_name": user[4],
            "is_teacher": bool(user[5]),
            "groupa": user[6]
        }
    except HTTPException:
        # Пробрасываем 404 без обёртки
        raise
    except Exception as e:
        # Прочие ошибки → 500
        raise HTTPException(status_code=500, detail=f"Ошибка: {str(e)}")


#-------------------------------------------
from pydantic import BaseModel
from ..session_store import set_user_keys, clear_user_keys, get_user_keys

class LLMSettings(BaseModel):
    api_key: str
    api_url: str

@router.post("/settings/{user_id}")
async def save_llm_settings(user_id: int, settings: LLMSettings):
    set_user_keys(user_id, settings.api_key, settings.api_url)
    return {"status": "ok", "message": "Ключи применены в памяти"}

@router.delete("/settings/{user_id}")
async def reset_llm_settings(user_id: int):
    clear_user_keys(user_id)
    return {"status": "ok", "message": "Ключи сброшены"}

from ..config import settings


@router.get("/check-llm/{user_id}")
async def check_llm_configured(user_id: int):
    """
    Проверяет, настроен ли LLM (есть ли ключ в памяти или в .env).
    Возвращает: {"configured": true/false}
    """
    # 1. Проверяем ключи в памяти для этого пользователя
    keys = get_user_keys(user_id)
    if keys and keys.get("api_key"):
        return {"configured": True, "source": "memory"}

    # 2. Проверяем .env (в зависимости от режима)
    if settings.LLM_MODE == 'proxy' and settings.PROXY_API_KEY:
        return {"configured": True, "source": "env"}
    elif settings.LLM_MODE == 'hfs' and settings.HFS_API_KEY:
        return {"configured": True, "source": "env"}
    elif settings.LLM_MODE == 'local':
        # Для Ollama ключ не нужен, но нужен URL
        return {"configured": True, "source": "local"}

    # Если ничего нет
    return {"configured": False}