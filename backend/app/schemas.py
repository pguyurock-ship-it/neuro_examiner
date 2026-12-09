"""
Модуль Pydantic-схем для валидации данных.

Все модели данных разделены на две группы:
    1. Модели БД — соответствуют таблицам (User, Subject, Exam, Dashboard).
    2. API модели — для запросов/ответов (UserRegister, UserLogin, Token).

Принцип:
    Поля с необязательными значениями используют Optional[...] = None.
    Поля с дефолтами — конкретные значения (не None).
    Все поля, которые могут прийти пустыми, имеют default.
"""

from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional


# ================================================================
# МОДЕЛИ БАЗЫ ДАННЫХ (СООТВЕТСТВУЮТ ТАБЛИЦАМ)
# ================================================================

class User(BaseModel):
    """
    Модель пользователя (таблица Users).

    Соответствует структуре таблицы Users в SQLite.
    """
    email: EmailStr = Field(..., description="Email (уникальный)")
    password_hash: str = Field(..., min_length=1, max_length=100,
                               description="Хэш пароля (SHA-256)")
    last_name: str = Field(..., min_length=2, max_length=100,
                           description="Фамилия")
    first_name: str = Field(..., min_length=2, max_length=100,
                            description="Имя")
    is_teacher: bool = Field(default=False,
                             description="True — преподаватель, False — студент")
    groupa: Optional[str] = Field(None, max_length=10,
                                  description="Группа (только для студентов)")

    @field_validator('groupa')
    @classmethod
    def validate_group(cls, v, info):
        """Проверяет, что студент имеет группу, а преподаватель — нет."""
        is_teacher = info.data.get('is_teacher', False)

        # Преподаватель не должен иметь группу
        if is_teacher and v is not None:
            raise ValueError("Преподаватель не должен иметь группу")

        # Студент должен иметь группу
        if not is_teacher and not v:
            raise ValueError("Студент должен иметь группу")

        return v


class Subject(BaseModel):
    """
    Модель предмета (таблица Subject).

    Содержит информацию о предмете и ссылки на FAISS-индексы для 3 уровней.
    """
    teacher_id: int = Field(..., description="ID преподавателя")
    name: str = Field(..., min_length=1, max_length=255,
                      description="Название предмета")

    # --- Уровень 1 (базовый) ---
    file_name_faiss_l_1: str = Field(..., max_length=100,
                                     description="Имя FAISS-индекса уровня 1")
    description_l_1: Optional[str] = Field(None, max_length=255,
                                           description="Описание уровня 1")

    # --- Уровень 2 (средний) ---
    file_name_faiss_l_2: str = Field(..., max_length=100,
                                     description="Имя FAISS-индекса уровня 2")
    description_l_2: Optional[str] = Field(None, max_length=255,
                                           description="Описание уровня 2")

    # --- Уровень 3 (сложный) ---
    file_name_faiss_l_3: str = Field(..., max_length=100,
                                     description="Имя FAISS-индекса уровня 3")
    description_l_3: Optional[str] = Field(None, max_length=255,
                                           description="Описание уровня 3")


class Exam(BaseModel):
    """
    Модель экзамена (таблица Exam).

    Хранит все данные о проведении экзамена.
    """
    teacher_id: int = Field(..., description="ID преподавателя")
    subject_id: int = Field(..., description="ID предмета")
    student_id: int = Field(..., description="ID студента")

    # --- Контент экзамена ---
    questions: str = Field(..., min_length=1,
                           description="Список вопросов в JSON")
    etalons_answer: Optional[str] = Field(None,
                                          description="Эталонные ответы в JSON")

    # --- Диалоги по уровням ---
    dialog_l_1: Optional[str] = Field(None, description="Диалог по вопросу 1")
    dialog_l_2: Optional[str] = Field(None, description="Диалог по вопросу 2")
    dialog_l_3: Optional[str] = Field(None, description="Диалог по вопросу 3")

    # --- Оценки (0–100 за уровень) ---
    score_l_1: Optional[int] = Field(None, ge=0, le=100)
    score_l_2: Optional[int] = Field(None, ge=0, le=100)
    score_l_3: Optional[int] = Field(None, ge=0, le=100)

    # --- Итоговые данные ---
    total_score: Optional[int] = Field(None, ge=0, le=300,
                                       description="Общая сумма баллов")
    recommendation: Optional[str] = Field(None,
                                          description="Рекомендации")

    # ← ИСПРАВЛЕНО: Optional[str], убран min_length
    date: Optional[str] = Field(None, max_length=20,
                                description="Дата экзамена (YYYY-MM-DD)")


class Dashboard(BaseModel):
    """
    Модель дашборда (таблица Dashboard).

    Содержит сгенерированный отчёт по экзамену.
    """
    teacher_id: int = Field(..., description="ID преподавателя")
    student_id: int = Field(..., description="ID студента")
    exam_id: int = Field(..., description="ID экзамена")

    # --- Отчёт ---
    report: Optional[str] = Field(None,
                                  description="Полный отчёт в JSON")
    total_score: Optional[int] = Field(None, ge=0, le=300,
                                       description="Итоговый балл")

    # ← ИСПРАВЛЕНО: default вместо ... (не падает, если пусто)
    grade: str = Field(default="нет", max_length=25,
                       description="Оценка словесно")
    verdict: str = Field(default="не сдал", max_length=25,
                         description="Вердикт: сдал/не сдал")
    recommendation: Optional[str] = Field(None,
                                          description="Рекомендации")
    date: Optional[str] = Field(None, max_length=20,
                                description="Дата создания отчёта")


# ================================================================
# API МОДЕЛИ (ДЛЯ ЗАПРОСОВ И ОТВЕТОВ)
# ================================================================

class UserRegister(BaseModel):
    """Модель для регистрации пользователя."""
    email: EmailStr = Field(..., description="Email")
    password: str = Field(..., min_length=4, description="Пароль")
    last_name: str = Field(..., min_length=2, description="Фамилия")
    first_name: str = Field(..., min_length=2, description="Имя")
    is_teacher: bool = Field(False, description="Преподаватель или студент")
    groupa: Optional[str] = Field(None, description="Группа (для студентов)")


class UserLogin(BaseModel):
    """Модель для входа в систему."""
    email: EmailStr = Field(..., description="Email")
    password: str = Field(..., description="Пароль")


class Token(BaseModel):
    """Модель JWT-токена для авторизации."""
    access_token: str = Field(..., description="JWT токен доступа")
    token_type: str = Field("bearer", description="Тип токена")


class SubjectCreate(BaseModel):
    """Модель для создания предмета."""
    name: str = Field(..., min_length=1, description="Название предмета")
    description_l_1: Optional[str] = Field(None, description="Описание уровня 1")
    description_l_2: Optional[str] = Field(None, description="Описание уровня 2")
    description_l_3: Optional[str] = Field(None, description="Описание уровня 3")


class ExamCreate(BaseModel):
    """Модель для создания экзамена."""
    subject_id: int = Field(..., description="ID предмета")
    student_id: int = Field(..., description="ID студента")


class ExamAnswer(BaseModel):
    """Модель для ответа студента на экзамене."""
    answer: str = Field(..., description="Ответ студента на текущий вопрос")