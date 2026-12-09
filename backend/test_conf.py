
import os
import sys
import json
from app.config import settings


# ================================================================
# ТЕСТИРОВАНИЕ CONFIG 
# ================================================================

# Общии настройки
def test_general():
    print("\nНастройки приложения")
    print(f"APP_NAME: {settings.APP_NAME}")
    print(f"APP_VERSION: {settings.APP_VERSION}")
    print(f"HOST: {settings.HOST}")
    print(f"PORT: {settings.PORT}")
    print(f"RELOAD: {settings.RELOAD}")
    print(f"LOG_LEVEL: {settings.LOG_LEVEL}")
    print(f"APP_NAME: {settings.DEBUG}")
    print("="*50)


# Настройки LLM
def test_llm():
    print("\n Настройки ЛЛМ")
    print(f"Режим моделей: {settings.LLM_MODE}")
    print(f"Температура: {settings.TEMPERATURE}")
    print(f"Ограничение длины ответа: {settings.MAX_TOKENS}")
    print(f"Максимальное время ожидания ответа: {settings.TIMEOUT}")
    print(f"Количество повторных попыток при сбое: {settings.MAX_RETRIES}")
    print("-"*50)
    
    print("\nЛокальная:")
    print(f"Модель ЛЛМ: {settings.LOCAL_LLM_MODEL}")
    print(f"Модель Эмбэдинга: {settings.LOCAL_EMBDIG_MODEL}")
    print(f"Адрес: {settings.LOCAL_URL}")
    print("-"*50)

    print("\nПрокси:")
    print(f"API ключ: {settings.PROXY_API_KEY}")
    print(f"Модель ЛЛМ: {settings.PROXY_LLM_MODEL}")
    print(f"Модель Эмбэдинга: {settings.PROXY_EMBDIG_MODEL}")
    print(f"Адрес: {settings.PROXY_URL}")
    print("-"*50)

    print("\nHuggingface:")
    print(f"API ключ: {settings.HFS_API_KEY}")
    print(f"Модель ЛЛМ: {settings.HFS_LLM_MODEL}")
    print(f"Модель Эмбэдинга: {settings.HFS_EMBDIG_MODEL}")
    print(f"Адрес: {settings.HFS_URL}")
    print("="*50)


# Проверка RAG
def test_rag():
    print("\n Настройки RAG") 
    print(f"Размер чанков: {settings.CHUNK_MIN_LENGTH}")
    print(f"Кол-во релевантных чанков: {settings.TOP_K}")    
    print("="*50)


# Проверка дирректории
def test_dir():
    print("\nПроверка путей к каталогам:")
    print(f"Базовая дирректория: {settings.BASE_DIR}")
    print(f"Бэкконд: {settings.BACKEND_DIR}")
    print(f"БД: {settings.DATA_DIR}")
    print(f"FAISS: {settings.FAISS_DIR}")    
    print("="*50)        



# Пуск тестирования
if __name__ == "__main__":
    test_general()
    test_llm()
    test_rag()
    test_dir()