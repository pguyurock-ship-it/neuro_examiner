"""
Экспорт всех таблиц SQLite в один Excel-файл.
Каждая таблица → отдельный лист.
"""
import sqlite3
from pathlib import Path

import pandas as pd


# Путь к БД
DB_PATH = Path(__file__).parent / "data" / "tables.db"

# Путь к итоговому Excel-файлу
EXCEL_PATH = Path(__file__).parent / "data" / "export.xlsx"

# Таблицы для экспорта
TABLES = ["Users", "Subject", "Exam", "Dashboard"]


def export_db_to_excel():
    """Читает все таблицы из SQLite и сохраняет в Excel."""
    if not DB_PATH.exists():
        raise FileNotFoundError(f"БД не найдена: {DB_PATH}")

    print(f"📂 БД:    {DB_PATH}")
    print(f"📊 Excel: {EXCEL_PATH}")

    # Подключаемся к БД
    conn = sqlite3.connect(DB_PATH)

    try:
        # Создаём Excel-файл с несколькими листами
        with pd.ExcelWriter(EXCEL_PATH, engine="openpyxl") as writer:
            for table in TABLES:
                try:
                    # Читаем таблицу целиком
                    df = pd.read_sql_query(f"SELECT * FROM {table}", conn)

                    # Записываем на отдельный лист
                    df.to_excel(writer, sheet_name=table, index=False)

                    print(f"  ✅ {table}: {len(df)} строк, {len(df.columns)} колонок")

                except Exception as e:
                    print(f"  ⚠️  {table}: ошибка — {e}")

        print(f"\n🎉 Готово! Откройте: {EXCEL_PATH}")

    finally:
        conn.close()


if __name__ == "__main__":
    export_db_to_excel()