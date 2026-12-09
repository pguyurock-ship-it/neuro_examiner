# ============================================================================
# МОДУЛЬ: Менеджер для работы с LLM (Large Language Model)
# ============================================================================
"""
Модуль предоставляет класс LLMManager для взаимодействия с языковыми моделями
через OpenAI-совместимый API (Hugging Face Router / ProxyAPI / Ollama).

Основные возможности:
    - Подключение к LLM через единый интерфейс (local/proxy/hfs)
    - Использование ключей пользователя из памяти (session_store) или из .env
    - Отправка запросов с системным промптом
    - Обработка ошибок без падения программы
    - Генерация экзаменационных вопросов
    - Проведение экзамена (агентская система)
    - Подведение итогов
"""

import json                                 # Работа с JSON (для заглушек)
from datetime import datetime               # Работа с датой/временем

from langchain_community.llms import Ollama # Локальная модель Ollama
from langchain_openai import ChatOpenAI     # OpenAI-совместимый клиент

from .config import settings                # Данные конфигурации
from .session_store import get_user_keys    # Ключи из памяти


# ============================================================================
# КЛАСС ДЛЯ УПРАВЛЕНИЯ LLM
# ============================================================================

class LLMManager:
    """
    Менеджер для работы с языковыми моделями.

    Поддерживаемые режимы (settings.LLM_MODE):
        - 'hfs'   — Hugging Face Router API
        - 'proxy' — ProxyAPI (OpenAI-совместимый)
        - 'local' — локальный Ollama
    """

    def __init__(self, user_id: int = None):
        """
        Инициализирует клиент LLM.
        
        Args:
            user_id: ID пользователя. Если передан, пытаемся взять его ключи из памяти.
        """
        self.answer = ''
        self.user_id = user_id
        
        # 1. Пытаемся получить ключи из памяти сессии
        user_api_key = None
        user_api_url = None
        
        if self.user_id:
            keys = get_user_keys(self.user_id)
            if keys:
                user_api_key = keys.get("api_key")
                user_api_url = keys.get("api_url")

        # --------------------------------------------------------------------
        # HUGGING FACE (Router API)
        # --------------------------------------------------------------------
        if settings.LLM_MODE == 'hfs':
            api_key = user_api_key or settings.HFS_API_KEY
            api_url = user_api_url or settings.HFS_URL
            
            if not api_key:
                raise ValueError("HFS_API_KEY не установлен ни в памяти, ни в .env файле")

            self.llm = ChatOpenAI(
                model=settings.HFS_LLM_MODEL,
                api_key=api_key,
                base_url=api_url,
                temperature=settings.TEMPERATURE,
                max_tokens=settings.MAX_TOKENS,
                timeout=settings.TIMEOUT,
                max_retries=settings.MAX_RETRIES,
                extra_body={"reasoning_effort": "low"}
            )
            print(f"✅ LLM инициализирована: hfs / {settings.HFS_LLM_MODEL}")

        # --------------------------------------------------------------------
        # PROXY (OpenAI-совместимый)
        # --------------------------------------------------------------------
        elif settings.LLM_MODE == 'proxy':
            api_key = user_api_key or settings.PROXY_API_KEY
            api_url = user_api_url or settings.PROXY_URL
            
            if not api_key:
                raise ValueError("PROXY_API_KEY не установлен ни в памяти, ни в .env файле")

            self.llm = ChatOpenAI(
                model=settings.PROXY_LLM_MODEL,
                api_key=api_key,
                base_url=api_url,
                temperature=settings.TEMPERATURE,
                max_tokens=settings.MAX_TOKENS,
                timeout=settings.TIMEOUT,
                max_retries=settings.MAX_RETRIES                
            )
            print(f"✅ LLM инициализирована: proxy / {settings.PROXY_LLM_MODEL}")

        # --------------------------------------------------------------------
        # LOCAL (Ollama)
        # --------------------------------------------------------------------
        elif settings.LLM_MODE == 'local':
            # Ollama не требует ключа, но если пользователь передал URL — используем его
            base_url = user_api_url or settings.LOCAL_URL
            
            self.llm = Ollama(
                model=settings.LOCAL_LLM_MODEL,
                base_url=base_url,
                temperature=settings.TEMPERATURE,
                num_predict=settings.MAX_TOKENS,
                timeout=settings.TIMEOUT
            )
            print(f"✅ LLM инициализирована: local / {settings.LOCAL_LLM_MODEL}")

        # --------------------------------------------------------------------
        # НЕИЗВЕСТНЫЙ РЕЖИМ
        # --------------------------------------------------------------------
        else:
            raise ValueError(f"❌ Неизвестный режим LLM: {settings.LLM_MODE}")

    # ========================================================================
    # ПРИВАТНЫЙ МЕТОД: ЗАПРОС К LLM
    # ========================================================================

    def _answer(self, system: str, query: str, history: str = '') -> str:
        """Отправляет запрос к LLM и возвращает JSON-СТРОКУ."""
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": f"{query}\n\nИстория: {history}"},
        ]

        try:
            answer = self.llm.invoke(messages)           

            if hasattr(answer, 'content'):
                content = answer.content
            elif isinstance(answer, str):
                content = answer
            else:
                content = str(answer)

            if not content or not content.strip():
                print("⚠️  LLM вернула пустой ответ")
                return json.dumps({
                    "error": "LLM вернула пустой ответ",
                    "end_survey": True
                }, ensure_ascii=False)

            self.answer = content
            return content

        except Exception as e:
            print(f"❌ Ошибка LLM: {type(e).__name__}: {e}")
            return json.dumps({
                "error": f"{type(e).__name__}: {e}",
                "end_survey": True
            }, ensure_ascii=False)

    # ========================================================================
    # ПУБЛИЧНЫЕ МЕТОДЫ
    # ========================================================================

    def agent_questions(self, fragments: str) -> str:
        """Генерирует экзаменационный вопрос и эталонный ответ."""
        system = settings.SYSTEM_PROMT_QUESTION
        query = f'Вот учебный материал: {fragments}. Придумай вопрос и эталонный ответ на него.'
        return self._answer(system, query)

    def agents_exem(self, N_question: int, question: str,
                    answer_student: str, dialog: str) -> str:
        """Проводит один шаг экзамена (агентская система)."""
        system = settings.SYSTEM_PROMT_EXAM
        now = datetime.now()
        formatted = now.strftime("%d.%m.%Y - %H:%M")

        query = (
            f'Это дата {formatted}. '
            f'Это количество вопросов {N_question}. '
            f'Это заданный вопрос {question}. '
            f'Это ответ на этот вопрос {answer_student}. '
            f'Проведи экзамен и выполни анализ полноты, осмысленности ответа. '
            f'При анализе пользуйся Основным вопросом и Эталонным ответом, '
            f'которые находятся в начале ИСТОРИИ ДИАЛОГА: {dialog}.'
        )
        return self._answer(system, query, dialog)

    def agent_finish(self, dlg: str) -> str:
        """Подводит итоги экзамена."""
        system = settings.SYSTEM_PROMT_FINISH
        query = f'Это диалог экзамена {dlg}. Выведи отчет в JSON формате.'
        return self._answer(system, query)