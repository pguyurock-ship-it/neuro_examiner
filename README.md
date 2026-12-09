```markdown
# Нейроэкзаменатор

Многоагентная RAG-система для автоматической генерации экзаменационных вопросов и проведения экзамена в диалоговом режиме с LLM.

## Что делает

- Загружает учебные материалы (`.txt`, `.pdf`, `.docx`).
- Генерирует вопросы и эталонные ответы на основе лекций (RAG).
- Проводит экзамен в чате через WebSocket.
- Оценивает ответы и формирует отчеты с рекомендациями для преподавателя и студента.
- **Позволяет пользователям (преподавателям и студентам) использовать свои API-ключи LLM** через удобный интерфейс в личном кабинете.

## Архитектура

```text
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

```text
backend/app/
├── main.py           # FastAPI
├── config.py         # настройки + промпты
├── db_manager.py     # SQLite
├── emb_manager.py    # RAG + FAISS (поддержка ключей пользователя)
├── llm_manager.py    # LLM-обертка (поддержка ключей пользователя)
├── services.py       # бизнес-логика
├── session_store.py  # хранение API-ключей в памяти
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

deploy/               # файлы для развертывания (nginx, systemd, .env)
```

## Запуск (локально)

1. Установите Python 3.11 (рекомендуется).
2. Создайте виртуальную среду и установите зависимости:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # для Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

3. Создайте файл `.env` в папке `backend/` (на основе `.env.example`) и укажите ваши ключи:

```env
LLM_MODE=proxy
PROXY_API_KEY=ваш-ключ
CORS_ORIGINS=*
```

4. Запустите сервер:

```bash
python -m app.main
```

Открыть: **http://127.0.0.1:8000** · Swagger: **/docs**

## Настройка API-ключей в личном кабинете

1. Войдите как преподаватель или студент.
2. Нажмите на иконку **шестеренки** ⚙️ в правом верхнем углу.
3. Введите ваш **API KEY** и **API URL** (например, от ProxyAPI).
4. Нажмите «Применить».

> **Важно:** Ключи хранятся только в оперативной памяти сервера. При выходе из системы или перезапуске сервера они удаляются. Если ключ не введен, система попытается использовать ключ из файла `.env`.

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
| POST | `/api/auth/settings/{user_id}` | сохранить API-ключ в памяти |
| DELETE | `/api/auth/settings/{user_id}` | удалить API-ключ из памяти |
| GET | `/api/auth/check-llm/{user_id}` | проверить наличие ключа |
| POST | `/api/subjects/create` | предмет + файлы |
| POST | `/api/exams/create` | создать экзамен |
| WS | `/api/exams/ws/{id}` | прохождение экзамена |
| GET | `/api/dashboard/teacher/{t}/{e}` | отчет преподавателю |
| GET | `/api/dashboard/student/{s}/{e}` | отчет студенту |

## Развертывание на VPS (Beget)

В папке `backend/deploy/` находятся готовые файлы для деплоя:
- `neuro_examiner.service` — служба systemd.
- `nginx.conf` — конфигурация Nginx (с проксированием WebSocket).
- `.env.example` — пример переменных окружения.
- `README.md` — пошаговая инструкция.

**Краткий план:**
1. Установите Python 3.11, Nginx, Git на сервер.
2. Склонируйте репозиторий в `/opt/neuro_examiner`.
3. Создайте виртуальную среду и установите зависимости.
4. Настройте `.env`.
5. Скопируйте `neuro_examiner.service` в `/etc/systemd/system/` и запустите.
6. Настройте Nginx и выпустите SSL-сертификат (Certbot).

## Ограничения

- Нет JWT — пользователь в `localStorage`.
- SHA-256 без соли для паролей.
- `.doc` не поддерживается (только `.docx`).
- Нет каскадного удаления связанных записей.
- Ключи API хранятся в памяти (не в БД).

## Лицензия

MIT · Автор: Юрий Аношкин
```

После замены файла сделайте коммит и отправьте на GitHub:

```powershell
git add README.md
git commit -m "Исправлено форматирование README"
git push origin main
```

Если снова выскочит ошибка про `fetch first`, выполните:
```powershell
git pull origin main --rebase
git push origin main
```