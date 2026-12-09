"""
Модуль управления эмбеддингами и векторной базой FAISS.
"""

import uuid                                     # Генерация уникальных имён индексов
import zipfile                                  # Проверка DOCX как ZIP-архива
from pathlib import Path                        # Удобная работа с путями
from typing import List                         # Аннотации типов

import docx                                     # Работа с DOCX (python-docx)
import PyPDF2                                   # Извлечение текста из PDF

from langchain_community.vectorstores import FAISS                          # FAISS-хранилище
from langchain_core.documents import Document                               # Класс документа
from langchain_huggingface import HuggingFaceEmbeddings                     # Эмбеддинги HF
from langchain_ollama import OllamaEmbeddings                               # Эмбеддинги Ollama
from langchain_openai import OpenAIEmbeddings                               # Эмбеддинги OpenAI
from langchain_text_splitters import RecursiveCharacterTextSplitter         # Сплиттер текста

from .config import settings                    # Общая конфигурация
from .session_store import get_user_keys        # Ключи из памяти


class EmbFsManager:
    """
    Менеджер для работы с эмбеддингами и FAISS.
    """

    def __init__(self, user_id: int = None):
        """
        Инициализирует менеджер эмбеддингов.
        
        Args:
            user_id: ID пользователя для получения его API-ключей из памяти.
        """
        self.user_id = user_id

        # --- Параметры чанкинга ---
        self.CHUNK_SIZE = settings.CHUNK_MIN_LENGTH
        self.CHUNK_OVERLAP = getattr(settings, 'OVERLAP', 200)
        self.K_CHUNKS = settings.TOP_K

        # --- Атрибуты экземпляра ---
        self.text = ''                # Извлечённый текст
        self.chunks = []              # Список Document-чанков
        self.db_faiss = None          # Объект FAISS
        self.name_bd_faiss = ''       # Имя текущего индекса
        self.relevant_chunks = []     # Найденные релевантные чанки

        # --- Получение ключей из памяти (если есть) ---
        user_api_key = None
        user_api_url = None
        if self.user_id:
            keys = get_user_keys(self.user_id)
            if keys:
                user_api_key = keys.get("api_key")
                user_api_url = keys.get("api_url")

        # --- Выбор модели эмбеддингов ---
        if settings.LLM_MODE == 'hfs':
            api_key = user_api_key or settings.HFS_API_KEY
            self.embeddings = HuggingFaceEmbeddings(
                model_name=settings.HFS_EMBDIG_MODEL,
                model_kwargs={"token": api_key}
            )
            print(f"✅ HuggingFace Embeddings: {settings.HFS_EMBDIG_MODEL}")

        elif settings.LLM_MODE == 'proxy':
            api_key = user_api_key or settings.PROXY_API_KEY
            api_url = user_api_url or settings.PROXY_URL
            
            self.embeddings = OpenAIEmbeddings(
                api_key=api_key,
                base_url=api_url,
                model=settings.PROXY_EMBDIG_MODEL
            )
            print(f"✅ Proxy Embeddings: {settings.PROXY_EMBDIG_MODEL}")

        elif settings.LLM_MODE == 'local':
            api_url = user_api_url or settings.LOCAL_URL
            self.embeddings = OllamaEmbeddings(
                model=settings.LOCAL_EMBDIG_MODEL,
                base_url=api_url
            )
            print(f"✅ Local Embeddings: {settings.LOCAL_EMBDIG_MODEL}")

        else:
            raise ValueError(f"❌ Неизвестный режим эмбеддингов: {settings.LLM_MODE}")

    # ========================================================================
    # ИЗВЛЕЧЕНИЕ ТЕКСТА ИЗ ФАЙЛА
    # ========================================================================

    def _extract_text(self, file_path: str) -> str:
        # ... (этот метод оставьте без изменений) ...
        self.text = ''
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Файл не найден: {file_path}")

        ext = path.suffix.lower()

        if ext == '.txt':
            with open(path, 'r', encoding='utf-8') as f:
                self.text = f.read()
            print(f"📄 .txt: {len(self.text)} символов")

        elif ext == '.pdf':
            try:
                text_parts = []
                with open(path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    for page in reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(page_text)
                self.text = "\n".join(text_parts)
                if not self.text.strip():
                    raise ValueError("Из PDF не удалось извлечь текст")
                print(f"📄 .pdf: {len(self.text)} символов")
            except Exception as e:
                raise Exception(f"Ошибка при чтении PDF: {e}")

        elif ext == '.docx':
            try:
                with zipfile.ZipFile(path, 'r') as z:
                    names = z.namelist()
                    if "word/document.xml" not in names:
                        raise ValueError(f"Файл {path.name} не является настоящим DOCX.")
            except zipfile.BadZipFile:
                raise ValueError(f"Файл {path.name} не является DOCX (не ZIP-архив).")

            try:
                doc_ = docx.Document(path)
                paragraphs = [p.text for p in doc_.paragraphs if p.text.strip()]
                self.text = "\n".join(paragraphs)
                for table in doc_.tables:
                    for row in table.rows:
                        row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                        if row_text:
                            self.text += "\n" + " | ".join(row_text)
                if not self.text.strip():
                    raise ValueError("Из .docx не удалось извлечь текст")
                print(f"📄 .docx: {len(self.text)} символов")
            except Exception as e:
                raise Exception(f"Ошибка при чтении DOCX: {e}")

        elif ext == '.doc':
            raise ValueError(f"Формат .doc не поддерживается. Пересохраните в .docx.")

        else:
            raise ValueError(f"Неподдерживаемый формат: {ext}. Поддерживаются: .txt, .pdf, .docx")

        return self.text

    # ========================================================================
    # РАЗБИЕНИЕ ТЕКСТА НА ЧАНКИ
    # ========================================================================

    def _splitter(self, text: str) -> None:
        # ... (этот метод оставьте без изменений) ...
        self.chunks = []
        text_splitter = RecursiveCharacterTextSplitter(
            separators=["\n\n", "\n", ". ", " ", ""],
            chunk_size=self.CHUNK_SIZE,
            chunk_overlap=self.CHUNK_OVERLAP,
            length_function=len,
            is_separator_regex=False
        )
        chunk_texts = text_splitter.split_text(text)
        for i, chunk in enumerate(chunk_texts):
            if chunk.strip():
                self.chunks.append(
                    Document(
                        page_content=chunk,
                        metadata={'chunk_id': i, 'chunk_name': f'Чанк_{i + 1}', 'chunk_size': len(chunk)}
                    )
                )
        print(f"✅ Создано чанков: {len(self.chunks)}")

    # ========================================================================
    # СОЗДАНИЕ FAISS-ИНДЕКСА
    # ========================================================================

    def _bd_faiss(self) -> None:
        # ... (этот метод оставьте без изменений) ...
        if not self.chunks:
            raise ValueError("Нет чанков для создания векторной базы")
        settings.FAISS_DIR.mkdir(parents=True, exist_ok=True)
        self.db_faiss = FAISS.from_documents(documents=self.chunks, embedding=self.embeddings)
        index_path = settings.FAISS_DIR / self.name_bd_faiss
        self.db_faiss.save_local(str(index_path))
        print(f"✅ FAISS-индекс сохранён: {index_path}")

    # ========================================================================
    # ПУБЛИЧНЫЙ МЕТОД: СОЗДАНИЕ ИНДЕКСА ИЗ ФАЙЛА
    # ========================================================================

    def set_bd_faiss(self, file_path: str) -> str:
        # ... (этот метод оставьте без изменений) ...
        print(f"📂 Обработка файла: {file_path}")
        self._extract_text(file_path)
        self.name_bd_faiss = str(uuid.uuid4())
        if isinstance(self.text, list):
            self.text = " ".join(self.text)
        elif not isinstance(self.text, str):
            self.text = str(self.text)
        if not self.text.strip():
            raise ValueError("Извлечённый текст пуст")
        self._splitter(self.text)
        self._bd_faiss()
        print(f"✅ FAISS-индекс создан: {self.name_bd_faiss}")
        return self.name_bd_faiss

    # ========================================================================
    # ПУБЛИЧНЫЙ МЕТОД: ПОИСК РЕЛЕВАНТНЫХ ЧАНКОВ
    # ========================================================================

    def get_relevant_chunks(self, file_name_faiss: str, query: str) -> List[str]:
        # ... (этот метод оставьте без изменений) ...
        if not query or not query.strip():
            return []
        index_path = settings.FAISS_DIR / file_name_faiss
        if not index_path.exists():
            raise FileNotFoundError(f"FAISS-индекс не найден: {index_path}")
        try:
            db_faiss = FAISS.load_local(
                folder_path=str(index_path),
                embeddings=self.embeddings,
                allow_dangerous_deserialization=True
            )
            retriever = db_faiss.as_retriever(
                search_type="similarity",
                search_kwargs={"k": settings.TOP_K}
            )
            results = retriever.invoke(query)
            self.relevant_chunks = [doc.page_content for doc in results]
            print(f"✅ Найдено релевантных чанков: {len(self.relevant_chunks)}")
            return self.relevant_chunks
        except Exception as e:
            print(f"⚠️  Ошибка загрузки FAISS-индекса: {type(e).__name__}: {e}")
            return []