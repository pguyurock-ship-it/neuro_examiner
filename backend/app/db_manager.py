# ============================================================================
# МОДУЛЬ: Менеджер для работы с базой данных SQLite
# ============================================================================
"""
Модуль предоставляет класс DBManager для взаимодействия с SQLite БД.

Основные возможности:
    - Создание таблиц (Users, Subject, Exam, Dashboard)
    - CRUD-операции (Create, Read, Update, Delete)
    - Хеширование паролей (SHA-256)
    - Генерация уникальных имён файлов (UUID)
    - Безопасное выполнение SQL-запросов
    - Автоматическое переоткрытие БД при необходимости

Ключевой принцип:
    Все методы безопасны к закрытой БД — `_ensure_connection`
    переоткрывает соединение, если оно было закрыто.

Автор: Юрий Аношкин
Версия: 2.0.0 (рефакторинг: защита от закрытой БД)
Лицензия: MIT
"""

# ============================================================================
# ИМПОРТ БИБЛИОТЕК
# ============================================================================

import hashlib                              # Хеширование паролей (SHA-256)
import os                                   # Работа с файловой системой
import sqlite3                              # Драйвер SQLite
import uuid                                 # Генерация UUID
from datetime import datetime               # Работа с датой
from pathlib import Path                    # Работа с путями

from pydantic import BaseModel              # Базовый класс Pydantic-моделей

from .config import settings                # Конфигурация (пути, режимы)


# ============================================================================
# КЛАСС ДЛЯ УПРАВЛЕНИЯ БАЗОЙ ДАННЫХ
# ============================================================================

class DBManager:
    """
    Менеджер для работы с SQLite базой данных.

    Обеспечивает:
        - Автоматическое создание таблиц.
        - Безопасные CRUD-операции.
        - Валидацию данных через Pydantic.
        - Хеширование паролей.

    Атрибуты класса:
        PATH_BD (Path): Путь к директории с БД.
        NAME_BD (str): Имя файла БД.

    Атрибуты экземпляра:
        conn: Соединение с SQLite.
        cursor: Курсор для выполнения запросов.
    """

    # Путь к директории с БД
    PATH_BD = settings.DATA_DIR

    # Имя файла БД
    NAME_BD = "tables.db"

    # ========================================================================
    # КОНСТРУКТОР
    # ========================================================================

    def __init__(self):
        """
        Инициализирует подключение к SQLite.

        Примечания:
            - Если файла БД нет — он будет создан.
            - Включаются внешние ключи (PRAGMA foreign_keys = ON).
        """
        # Полный путь к файлу БД
        self.db_path = self.PATH_BD / self.NAME_BD

        # Создаём соединение
        self.conn = sqlite3.connect(str(self.db_path))
        self.cursor = self.conn.cursor()

        # Включаем поддержку внешних ключей
        self.cursor.execute("PRAGMA foreign_keys = ON")

    # ========================================================================
    # ПРИВАТНЫЙ МЕТОД: ПРОВЕРКА СОЕДИНЕНИЯ
    # ========================================================================

    def _ensure_connection(self):
        """
        Проверяет, что соединение с БД открыто.
        Если закрыто — переоткрывает.

        Вызывается в начале каждого метода, работающего с cursor.
        Защищает от ошибки `Cannot operate on a closed database`.
        """
        try:
            # Проверяем соединение простым запросом
            self.cursor.execute("SELECT 1")
        except (sqlite3.ProgrammingError, AttributeError):
            # Соединение закрыто — переоткрываем
            print("⚠️  БД была закрыта. Переоткрываем соединение...")
            self.conn = sqlite3.connect(str(self.db_path))
            self.cursor = self.conn.cursor()
            self.cursor.execute("PRAGMA foreign_keys = ON")

    # ========================================================================
    # СОХРАНЕНИЕ И ЗАКРЫТИЕ
    # ========================================================================

    def _save(self):
        """Сохраняет изменения (COMMIT текущей транзакции)."""
        self._ensure_connection()
        self.conn.commit()

    def close(self):
        """
        Закрывает соединение с БД.

        Безопасен для повторного вызова — если уже закрыто,
        ничего не делает.
        """
        try:
            if self.conn:
                self.conn.close()
                print("🔌 Соединение с БД закрыто")
        except Exception as e:
            print(f"⚠️  Ошибка при закрытии БД: {e}")

    # ========================================================================
    # СТАТИЧЕСКИЕ МЕТОДЫ
    # ========================================================================

    @staticmethod
    def hash(password: str) -> str:
        """
        Хеширует строку через SHA-256.

        Args:
            password: Строка для хеширования (обычно пароль).

        Returns:
            str: Hex-представление SHA-256 хеша.
        """
        return hashlib.sha256(password.encode()).hexdigest()

    @staticmethod
    def unique(name_file: str) -> str:
        """
        Генерирует уникальное имя файла с сохранением расширения.

        Args:
            name_file: Исходное имя файла (с расширением).

        Returns:
            str: UUID + исходное расширение.

        Пример:
            >>> DBManager.unique("document.pdf")
            "550e8400-e29b-41d4-a716-446655440000.pdf"
        """
        ext = Path(name_file).suffix
        return f"{uuid.uuid4()}{ext}"

    # ========================================================================
    # СОЗДАНИЕ ТАБЛИЦ
    # ========================================================================

    def _create_users(self):
        """Создаёт таблицу Users (пользователи)."""
        self._ensure_connection()
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email VARCHAR(255) NOT NULL UNIQUE,
                password_hash VARCHAR NOT NULL,
                last_name VARCHAR(100) NOT NULL,
                first_name VARCHAR(100) NOT NULL,
                is_teacher BOOLEAN NOT NULL,
                groupa VARCHAR(10),
                date DATE
            )
        """)
        self._save()

    def _create_subject(self):
        """Создаёт таблицу Subject (предметы)."""
        self._ensure_connection()
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Subject (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                teacher_id INTEGER NOT NULL,
                name VARCHAR(300) NOT NULL,
                file_name_faiss_l_1 VARCHAR(100) NOT NULL,
                description_l_1 TEXT,
                file_name_faiss_l_2 VARCHAR(100) NOT NULL,
                description_l_2 TEXT,
                file_name_faiss_l_3 VARCHAR(100) NOT NULL,
                description_l_3 TEXT,
                date DATE,
                FOREIGN KEY (teacher_id) REFERENCES Users (id)
            )
        """)
        self._save()

    def _create_exam(self):
        """Создаёт таблицу Exam (экзамены)."""
        self._ensure_connection()
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Exam (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                teacher_id INTEGER NOT NULL,
                subject_id INTEGER NOT NULL,
                student_id INTEGER NOT NULL,
                questions TEXT NOT NULL,
                etalons_answer TEXT,
                dialog_l_1 TEXT,
                dialog_l_2 TEXT,
                dialog_l_3 TEXT,
                score_l_1 INTEGER,
                score_l_2 INTEGER,
                score_l_3 INTEGER,
                total_score INTEGER,
                recommendation TEXT,
                date DATE,
                FOREIGN KEY (teacher_id) REFERENCES Users (id),
                FOREIGN KEY (subject_id) REFERENCES Subject (id),
                FOREIGN KEY (student_id) REFERENCES Users (id)
            )
        """)
        self._save()

    def _create_dashboard(self):
        """Создаёт таблицу Dashboard (отчёты)."""
        self._ensure_connection()
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Dashboard (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                teacher_id INTEGER NOT NULL,
                student_id INTEGER NOT NULL,
                exam_id INTEGER NOT NULL,
                report TEXT,
                total_score INTEGER,
                grade VARCHAR(25),
                verdict VARCHAR(25),
                recommendation TEXT,
                date DATE,
                FOREIGN KEY (teacher_id) REFERENCES Users (id),
                FOREIGN KEY (student_id) REFERENCES Users (id),
                FOREIGN KEY (exam_id) REFERENCES Exam (id)
            )
        """)
        self._save()

    def create_db(self):
        """
        Создаёт все таблицы в правильном порядке.

        Порядок важен из-за внешних ключей:
            Users → Subject → Exam → Dashboard
        """
        print("📦 Создание таблиц в БД...")
        self._create_users()
        self._create_subject()
        self._create_exam()
        self._create_dashboard()
        print("✅ Таблицы в БД успешно созданы!")

    # ========================================================================
    # CRUD-ОПЕРАЦИИ
    # ========================================================================

    def _get_columns(self, table_name: str) -> list:
        """
        Возвращает список колонок таблицы.

        Используется для проверки, есть ли колонка 'date'
        перед её добавлением в INSERT.
        """
        self._ensure_connection()
        try:
            self.cursor.execute(f"PRAGMA table_info({table_name})")
            return [row[1] for row in self.cursor.fetchall()]
        except Exception:
            return []

    def add_data(self, table_name: str, data: BaseModel) -> int:
        """
        Добавляет новую запись в таблицу.

        Args:
            table_name: Имя таблицы.
            data: Pydantic-модель с данными.

        Returns:
            int: ID добавленной записи.

        Примечания:
            - Поля со значением None исключаются из запроса.
            - Дата добавляется только если колонка 'date' есть в таблице.
        """
        self._ensure_connection()

        # Преобразуем Pydantic-модель в dict (без None)
        dict_data = data.model_dump(exclude_none=True)

        # Добавляем дату только если колонка есть
        columns = self._get_columns(table_name)
        if 'date' in columns:
            dict_data['date'] = str(datetime.now().date())

        # Формируем SQL
        keys = list(dict_data.keys())
        values = list(dict_data.values())
        key_str = ', '.join(keys)
        placeholders = ', '.join(['?' for _ in values])

        sql = f"INSERT INTO {table_name} ({key_str}) VALUES ({placeholders})"

        # Выполняем
        self.cursor.execute(sql, values)
        self._save()

        return self.cursor.lastrowid

    def get_all_tablica(self, table_name: str) -> list:
        """Возвращает все записи из таблицы."""
        self._ensure_connection()
        self.cursor.execute(f"SELECT * FROM {table_name}")
        return self.cursor.fetchall()

    def get_row_tablica(self, table_name: str, field: str, value):
        """Возвращает первую запись по заданному полю или None."""
        self._ensure_connection()
        self.cursor.execute(
            f"SELECT * FROM {table_name} WHERE {field} = ?",
            (value,)
        )
        return self.cursor.fetchone()

    def table_exists(self, table_name: str) -> bool:
        """Проверяет существование таблицы."""
        self._ensure_connection()
        self.cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
            (table_name,)
        )
        return self.cursor.fetchone() is not None

    def delete_row(self, table_name: str, field: str, value):
        """Удаляет запись по заданному полю."""
        self._ensure_connection()
        self.cursor.execute(
            f"DELETE FROM {table_name} WHERE {field} = ?",
            (value,)
        )
        self._save()
        print(f"🗑️  Запись удалена из {table_name}")

    def update_row(self, table_name: str, field: str, value, updates: dict):
        """
        Обновляет запись в таблице.

        Args:
            table_name: Имя таблицы.
            field: Имя поля для поиска (обычно 'id').
            value: Значение поля.
            updates: Словарь с обновляемыми полями.
        """
        self._ensure_connection()

        # Фильтруем None-значения
        clean_updates = {k: v for k, v in updates.items() if v is not None}

        if not clean_updates:
            print("⚠️  Нет данных для обновления")
            return

        # Формируем SET-часть
        set_clause = ', '.join([f"{k} = ?" for k in clean_updates.keys()])
        values = list(clean_updates.values())
        values.append(value)

        sql = f"UPDATE {table_name} SET {set_clause} WHERE {field} = ?"

        self.cursor.execute(sql, values)
        self._save()

    def safe_execute(self, sql: str, params=None) -> bool:
        """
        Безопасно выполняет SQL-запрос с обработкой ошибок.

        Returns:
            bool: True при успехе, False при ошибке.
        """
        self._ensure_connection()
        try:
            if params:
                self.cursor.execute(sql, params)
            else:
                self.cursor.execute(sql)
            self._save()
            return True
        except sqlite3.OperationalError as e:
            print(f"❌ Ошибка SQL: {e}")
            return False
        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return False