"""
Утилиты для безопасной работы с данными.

Основные функции:
    - safe_parse: универсальный парсер ответа LLM (всегда возвращает dict)
    - safe_int: безопасное преобразование в int
    - safe_str: безопасное преобразование в str
    - safe_bool: безопасное преобразование в bool
    - extract_json: извлечение JSON из текста с Markdown-обёрткой
"""

import json
import re
from json_repair import repair_json


# ================================================================
# ПАРСИНГ ОТВЕТА LLM
# ================================================================

def safe_parse(response, default: dict = None) -> dict:
    """
    Универсальный парсер ответа LLM.

    Принимает dict, str, None — что угодно.
    Всегда возвращает dict.

    Логика:
        1. Если уже dict — возвращаем как есть.
        2. Если не строка или пустая — возвращаем default.
        3. Пробуем json.loads.
        4. Если не сработало — repair_json (чинит «сломанный» JSON).
        5. Если всё упало — возвращаем default.

    Args:
        response: Ответ от LLM (str, dict, None).
        default: Значение по умолчанию при ошибке.

    Returns:
        dict: Распарсенный ответ или default.

    Примеры:
        >>> safe_parse('{"key": "value"}')
        {'key': 'value'}

        >>> safe_parse({'key': 'value'})
        {'key': 'value'}

        >>> safe_parse('')
        {'error': 'Пустой ответ', 'end_survey': True}
    """
    # Значение по умолчанию — если ничего не передано
    if default is None:
        default = {"error": "Пустой ответ", "end_survey": True}

    # --- Уже dict ---
    if isinstance(response, dict):
        return response

    # --- Не строка (число, None, список) ---
    if not isinstance(response, str):
        return default

    # --- Пустая строка ---
    if not response.strip():
        return default

    # --- Пробуем стандартный json.loads ---
    try:
        result = json.loads(response)
        if isinstance(result, dict):
            return result
    except (json.JSONDecodeError, TypeError):
        pass

    # --- Пробуем repair_json ---
    try:
        result = repair_json(response, return_objects=True)
        if isinstance(result, dict):
            return result
    except Exception as e:
        print(f"⚠️  repair_json упал: {e}")

    # --- Ничего не сработало — возвращаем default ---
    return default


# ================================================================
# ПРЕОБРАЗОВАНИЕ ТИПОВ
# ================================================================

def safe_int(value, default: int = 0) -> int:
    """
    Безопасно преобразует значение в int.

    Работает со строками ("85", "85.5"), float (85.5), int (85), None.
    Округляет по правилам математики (85.5 → 86, 85.4 → 85).

    Args:
        value: Значение для преобразования.
        default: Значение по умолчанию.

    Returns:
        int: Преобразованное значение или default.

    Примеры:
        >>> safe_int("85")
        85

        >>> safe_int(85.5)
        86

        >>> safe_int(None)
        0

        >>> safe_int("abc")
        0
    """
    # None — сразу default
    if value is None:
        return default

    # Пробуем преобразовать
    try:
        return int(round(float(value)))
    except (ValueError, TypeError):
        return default


def safe_str(value, default: str = '') -> str:
    """
    Безопасно преобразует значение в строку.

    dict и list превращает в JSON-строку.

    Args:
        value: Значение для преобразования.
        default: Значение по умолчанию.

    Returns:
        str: Преобразованная строка или default.

    Примеры:
        >>> safe_str("text")
        'text'

        >>> safe_str({"a": 1})
        '{"a": 1}'

        >>> safe_str(None)
        ''
    """
    # None — сразу default
    if value is None:
        return default

    # Уже строка — возвращаем как есть
    if isinstance(value, str):
        return value

    # dict или list — преобразуем в JSON
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)

    # Всё остальное — str()
    return str(value)


def safe_bool(value, default: bool = False) -> bool:
    """
    Безопасно преобразует значение в bool.

    Понимает: True/False, "true"/"false", "да"/"нет",
    "1"/"0", 1/0, "yes"/"no".

    Args:
        value: Значение для преобразования.
        default: Значение по умолчанию.

    Returns:
        bool: Преобразованное значение или default.

    Примеры:
        >>> safe_bool("true")
        True

        >>> safe_bool("да")
        True

        >>> safe_bool(None)
        False

        >>> safe_bool("не знаю")
        False
    """
    # None — сразу default
    if value is None:
        return default

    # Уже bool
    if isinstance(value, bool):
        return value

    # Число (0 — False, остальное — True)
    if isinstance(value, (int, float)):
        return bool(value)

    # Строка
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ('true', '1', 'yes', 'да', 'истина', 'верно'):
            return True
        if v in ('false', '0', 'no', 'нет', 'ложь', 'неверно', ''):
            return False

    return default


# ================================================================
# ИЗВЛЕЧЕНИЕ JSON ИЗ ТЕКСТА
# ================================================================

def extract_json(text: str) -> dict:
    """
    Извлекает JSON-объект из текста, даже если он обёрнут
    в Markdown или содержит лишний текст.

    Полезно, когда LLM возвращает:
        "Конечно! Вот результат: ```json {"key": "value"} ```"

    Args:
        text: Текст с JSON.

    Returns:
        dict: Извлечённый JSON или пустой dict.

    Примеры:
        >>> extract_json('```json\\n{"key": "value"}\\n```')
        {'key': 'value'}

        >>> extract_json('Вот результат: {"key": "value"}')
        {'key': 'value'}
    """
    if not text or not isinstance(text, str):
        return {}

    # --- Убираем Markdown-обёртку ```json ... ``` ---
    if "```" in text:
        matches = re.findall(r'```(?:json)?\s*(.*?)\s*```', text, re.DOTALL)
        if matches:
            text = matches[0].strip()

    # --- Ищем JSON-объект в тексте ---
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        candidate = text[start:end + 1]
        return safe_parse(candidate)

    # --- Пробуем распарсить как есть ---
    return safe_parse(text)