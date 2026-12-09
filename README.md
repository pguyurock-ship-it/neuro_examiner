# Нейроэкзаменатор

Многоагентная RAG-система для автоматической генерации экзаменационных вопросов и проведения экзамена в диалоговом режиме с LLM.

## Что делает

- Загружает учебные материалы (`.txt`, `.pdf`, `.docx`).
- Генерирует вопросы и эталонные ответы на основе лекций (RAG).
- Проводит экзамен в чате через WebSocket.
- Оценивает ответы и формирует отчеты с рекомендациями для преподавателя и студента.

## Архитектура

```
Frontend (HTML/CSS/JS)
        │ HTTP + WebSocket
        ▼
FastAPI (routers → services)
        │
        ├── SQLite   (пользователи, предметы, экзамены)
        ├── FAISS    (векторные индексы лекций)
        └── LLM API  (Ollama / ProxyAPI / HuggingFace)
```

**RAG-конвейер:** извлечение текста → чанкинг → эмбеддинги → FAISS → поиск top-K → LLM-генерация.

**Агенты в промпте:** Оркестратор, Экзаменатор, Вопросник, Аналитик, Генератор отчета.

## Стек

- **Backend:** FastAPI, Pydantic v2, SQLite
- **RAG:** LangChain, FAISS, Sentence-Transformers / OpenAI Embeddings
- **LLM:** DeepSeek-V4-Flash / GPT-4o-mini / Ollama
- **Frontend:** HTML5, CSS3, Vanilla JS (ES-модули)

## Структура

```
backend/app/
├── main.py           # FastAPI
├── config.py         # настройки + промпты
├── db_manager.py     # SQLite
├── emb_manager.py    # RAG + FAISS
├── llm_manager.py    # LLM-обертка
├── services.py       # бизнес-логика
├── utils.py          # safe_parse
└── routers/          # auth, subjects, exams, dashboard

frontend/
├── index.html        # вход
├── student.html      # кабинет студента
├── teacher.html      # кабинет преподавателя
├── exam.html         # экзамен
├── dashboard.html    # отчеты
├── css/style.css
└── js/*.js
```

## Запуск

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# создать backend/.env (LLM_MODE, PROXY_API_KEY)
python -m app.main
```

Открыть: **http://127.0.0.1:8000** · Swagger: **/docs**

## Режимы LLM (`LLM_MODE`)

| Режим | LLM | Embeddings |
|---|---|---|
| `local` | Ollama | mxbai-embed-large |
| `proxy` | DeepSeek-V4-Flash | text-embedding-3-small |
| `hfs` | DeepSeek-V4-Flash | all-MiniLM-L6-v2 |

> Модель эмбеддингов должна совпадать при создании и загрузке FAISS-индекса.

## Ключевые эндпоинты

| Метод | Путь | Назначение |
|---|---|---|
| POST | `/api/auth/login` | вход |
| POST | `/api/auth/register` | регистрация |
| POST | `/api/subjects/create` | предмет + файлы |
| POST | `/api/exams/create` | создать экзамен |
| WS | `/api/exams/ws/{id}` | прохождение экзамена |
| GET | `/api/dashboard/teacher/{t}/{e}` | отчет преподавателю |
| GET | `/api/dashboard/student/{s}/{e}` | отчет студенту |


## Ограничения

- Нет JWT — пользователь в `localStorage`.
- SHA-256 без соли для паролей.
- `ws://localhost:8000` захардкожен в `exam.js`.
- `.doc` не поддерживается (только `.docx`).
- Нет каскадного удаления связанных записей.

## Лицензия

MIT · Автор: Юрий Аношкин