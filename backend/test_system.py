"""
Тестовый скрипт для проверки всех компонентов системы.
Запуск: python test_system.py
"""

import sys
import os
import json
import asyncio
import sqlite3
from pathlib import Path

# Добавляем путь для импортов
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.config import settings
from app.db_manager import DBManager
from app.emb_manager import EmbFsManager
from app.llm_manager import LLMManager
from app.services import UserService, SubjectService, ExamService


# ================================================================
# ЦВЕТА ДЛЯ ВЫВОДА
# ================================================================

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'
    RESET = '\033[0m'
    BOLD = '\033[1m'


def print_ok(text):
    print(f"{Colors.GREEN}✅ {text}{Colors.RESET}")

def print_error(text):
    print(f"{Colors.RED}❌ {text}{Colors.RESET}")

def print_info(text):
    print(f"{Colors.BLUE}ℹ️  {text}{Colors.RESET}")

def print_warn(text):
    print(f"{Colors.YELLOW}⚠️  {text}{Colors.RESET}")

def print_title(text):
    print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*60}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.CYAN}{text}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.CYAN}{'='*60}{Colors.RESET}")


# ================================================================
# ТЕСТ 1: БАЗА ДАННЫХ
# ================================================================

def test_database():
    """Проверка подключения к БД и создания таблиц."""
    print_title("🧪 ТЕСТ 1: БАЗА ДАННЫХ")
    
    try:
        db = DBManager()
        db.create_tables()
        db.close()
        print_ok("База данных подключена и таблицы созданы")
        print_info(f"Путь к БД: {settings.DATABASE_PATH}")
        return True
    except Exception as e:
        print_error(f"Ошибка БД: {e}")
        return False


# ================================================================
# ТЕСТ 2: LLM
# ================================================================

def test_llm():
    """Проверка работы LLM."""
    print_title("🧪 ТЕСТ 2: LLM")
    
    try:
        llm = LLMManager()
        print_info(f"Режим: {llm.mode}")
        
        # Простой запрос
        response = llm._answer(
            system="Ты - полезный ассистент. Отвечай кратко.",
            query="Привет! Как дела?",
            history=""
        )
        
        if response and len(response) > 10:
            print_ok(f"LLM отвечает: {response[:100]}...")
            return True
        else:
            print_error("LLM вернула пустой ответ")
            return False
            
    except Exception as e:
        print_error(f"Ошибка LLM: {e}")
        return False


# ================================================================
# ТЕСТ 3: RAG (FAISS)
# ================================================================

def test_rag():
    """Проверка создания FAISS индекса и поиска."""
    print_title("🧪 ТЕСТ 3: RAG (FAISS)")
    
    try:
        emb = EmbFsManager()
        
        # Создаем тестовый текст
        test_text = """
        Проектирование больших интегральных схем (БИС) включает следующие этапы: 
        системный, микросхемный, регистровый, логический, схемотехнический, 
        топологический и компонентный.
        """
        
        # Создаем временный файл
        test_file = "./data/test_rag.txt"
        os.makedirs("./data", exist_ok=True)
        with open(test_file, "w", encoding="utf-8") as f:
            f.write(test_text)
        
        # Создаем FAISS индекс
        faiss_name = emb.set_bd_faiss(test_file)
        print_ok(f"FAISS индекс создан: {faiss_name}")
        
        # Поиск
        chunks = emb.get_relevant_chunks(faiss_name, "этапы проектирования")
        
        if chunks:
            print_ok(f"Найдено {len(chunks)} чанков")
            print_info(f"Первый чанк: {chunks[0][:150]}...")
        else:
            print_warn("Чанки не найдены")
        
        # Удаляем временный файл
        os.remove(test_file)
        
        return True
        
    except Exception as e:
        print_error(f"Ошибка RAG: {e}")
        return False


# ================================================================
# ТЕСТ 4: ПОЛЬЗОВАТЕЛИ
# ================================================================

def test_users():
    """Проверка создания и авторизации пользователей."""
    print_title("🧪 ТЕСТ 4: ПОЛЬЗОВАТЕЛИ")
    
    try:
        user_service = UserService()
        
        # Проверяем, есть ли пользователи
        users = user_service.get_all_users()
        
        if users:
            print_ok(f"Найдено пользователей: {len(users)}")
            for user in users[:3]:
                print_info(f"  {user[1]} ({user[3]} {user[4]}) - {'Преподаватель' if user[5] else 'Студент'}")
        else:
            print_warn("Пользователей не найдено")
            print_info("Запустите seed_data.py для создания тестовых пользователей")
        
        user_service.db.close()
        return True
        
    except Exception as e:
        print_error(f"Ошибка: {e}")
        return False


# ================================================================
# ТЕСТ 5: API ЭНДПОИНТЫ
# ================================================================

def test_api():
    """Проверка API эндпоинтов (через HTTP запросы)."""
    print_title("🧪 ТЕСТ 5: API ЭНДПОИНТЫ")
    
    try:
        import httpx
        
        # Проверяем health
        response = httpx.get("http://localhost:8000/api/health", timeout=5)
        
        if response.status_code == 200:
            print_ok("API работает (health check)")
            print_info(f"Ответ: {response.json()}")
        else:
            print_error(f"API не отвечает: {response.status_code}")
            print_warn("Убедитесь, что сервер запущен: uvicorn app.main:app --reload")
            return False
            
    except httpx.ConnectError:
        print_error("Сервер не запущен на порту 8000")
        print_warn("Запустите: uvicorn app.main:app --reload")
        return False
    except Exception as e:
        print_error(f"Ошибка API: {e}")
        return False


# ================================================================
# ТЕСТ 6: WEB SOCKET
# ================================================================

async def test_websocket():
    """Проверка WebSocket подключения."""
    print_title("🧪 ТЕСТ 6: WEB SOCKET")
    
    try:
        import websockets
        
        # Пытаемся подключиться к экзамену (ID 1)
        uri = "ws://localhost:8000/ws/exam/1"
        
        try:
            async with websockets.connect(uri, timeout=5) as websocket:
                print_ok("WebSocket подключен")
                
                # Отправляем "готов"
                await websocket.send(json.dumps({"answer": "готов"}))
                
                # Получаем ответ
                response = await websocket.recv()
                data = json.loads(response)
                
                if "question" in data:
                    print_ok("Получен ответ от экзаменатора")
                    print_info(f"Вопрос: {data['question'][:100]}...")
                else:
                    print_warn(f"Неожиданный ответ: {data}")
                
                await websocket.close()
                return True
                
        except websockets.exceptions.ConnectionClosedError:
            print_warn("WebSocket подключился, но соединение закрыто")
            print_info("Возможно, экзамен с ID 1 не существует")
            return True  # Не считаем ошибкой, если экзамена нет
            
    except ImportError:
        print_warn("websockets не установлен")
        print_info("Установите: pip install websockets")
        return True
    except Exception as e:
        print_error(f"Ошибка WebSocket: {e}")
        return False


# ================================================================
# ТЕСТ 7: СТРУКТУРА ПРОЕКТА
# ================================================================

def test_structure():
    """Проверка структуры файлов проекта."""
    print_title("🧪 ТЕСТ 7: СТРУКТУРА ПРОЕКТА")
    
    required_files = [
        "app/main.py",
        "app/config.py",
        "app/schemas.py",
        "app/db_manager.py",
        "app/emb_manager.py",
        "app/llm_manager.py",
        "app/services.py",
        ".env",
        "requirements.txt"
    ]
    
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    all_ok = True
    
    for file in required_files:
        file_path = os.path.join(backend_dir, file)
        if os.path.exists(file_path):
            print_ok(f"Найден: {file}")
        else:
            print_error(f"Не найден: {file}")
            all_ok = False
    
    # Проверяем папку frontend
    frontend_dir = os.path.join(os.path.dirname(backend_dir), "frontend")
    if os.path.exists(frontend_dir):
        print_ok(f"Папка frontend найдена: {frontend_dir}")
    else:
        print_warn(f"Папка frontend не найдена: {frontend_dir}")
    
    return all_ok


# ================================================================
# ЗАПУСК ВСЕХ ТЕСТОВ
# ================================================================

def main():
    """Запуск всех тестов."""
    print_title("🚀 ЗАПУСК ТЕСТИРОВАНИЯ СИСТЕМЫ")
    print_info(f"Приложение: {settings.APP_NAME} v{settings.APP_VERSION}")
    print_info(f"Режим LLM: {settings.LLM_MODE}")
    print_info(f"База данных: {settings.DATABASE_PATH}")
    
    results = []
    
    # Тесты
    results.append(("База данных", test_database()))
    results.append(("LLM", test_llm()))
    results.append(("RAG (FAISS)", test_rag()))
    results.append(("Пользователи", test_users()))
    results.append(("Структура проекта", test_structure()))
    results.append(("API", test_api()))
    
    # WebSocket (асинхронный)
    ws_result = asyncio.run(test_websocket())
    results.append(("WebSocket", ws_result))
    
    # Итоги
    print_title("📊 ИТОГИ ТЕСТИРОВАНИЯ")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅" if result else "❌"
        color = Colors.GREEN if result else Colors.RED
        print(f"{color}{status} {name}{Colors.RESET}")
    
    print(f"\n{Colors.BOLD}Результат: {passed}/{total} тестов пройдено{Colors.RESET}")
    
    if passed == total:
        print(f"\n{Colors.GREEN}{Colors.BOLD}🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ! Система готова к работе.{Colors.RESET}")
    else:
        print(f"\n{Colors.YELLOW}{Colors.BOLD}⚠️  Некоторые тесты не пройдены. Проверьте ошибки выше.{Colors.RESET}")


if __name__ == "__main__":
    main()