"""
Точка входа FastAPI приложения.
"""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .db_manager import DBManager
from .routers import auth_router, subjects_router, exams_router, dashboard_router


# ================================================================
# LIFESPAN
# ================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    db = DBManager()
    db.create_db()
    db.close()

    print(f"✅ {settings.APP_NAME} v{settings.APP_VERSION} запущен")
    print(f"📍 Режим LLM: {settings.LLM_MODE}")
    print(f"📍 Сервер: http://{settings.HOST}:{settings.PORT}")

    yield


# ================================================================
# ПРИЛОЖЕНИЕ
# ================================================================

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    description="API для автоматизированного экзаменатора на основе RAG и LLM",
    lifespan=lifespan,
)

# --------------------------------------------------------------------
# CORS — из переменной окружения CORS_ORIGINS
# --------------------------------------------------------------------
_cors_env = os.getenv("CORS_ORIGINS", "").strip()
cors_origins = [o.strip() for o in _cors_env.split(",") if o.strip()] if _cors_env else ["*"]
allow_creds = cors_origins != ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=allow_creds,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ================================================================
# РОУТЕРЫ
# ================================================================

app.include_router(auth_router)
app.include_router(subjects_router)
app.include_router(exams_router)
app.include_router(dashboard_router)


# ================================================================
# СТАТИКА (ФРОНТЕНД)
# ================================================================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

if not os.path.exists(FRONTEND_DIR):
    FRONTEND_DIR = os.path.join(os.path.dirname(BASE_DIR), "frontend")

print(f"📁 Папка фронтенда: {FRONTEND_DIR}")

if os.path.exists(FRONTEND_DIR):
    app.mount("/css", StaticFiles(directory=os.path.join(FRONTEND_DIR, "css")), name="css")
    app.mount("/js", StaticFiles(directory=os.path.join(FRONTEND_DIR, "js")), name="js")
    print("✅ Фронтенд подключен")
else:
    print(f"❌ Папка frontend НЕ НАЙДЕНА по пути: {FRONTEND_DIR}")


def serve_html(filename: str):
    file_path = os.path.join(FRONTEND_DIR, filename)
    if os.path.exists(file_path):
        return FileResponse(file_path)
    return JSONResponse(status_code=404, content={"error": f"Файл {filename} не найден"})


@app.get("/")
async def index():
    return serve_html("index.html")

@app.get("/student")
async def student_page():
    return serve_html("student.html")

@app.get("/teacher")
async def teacher_page():
    return serve_html("teacher.html")

@app.get("/exam")
async def exam_page():
    return serve_html("exam.html")

@app.get("/dashboard")
async def dashboard_page():
    return serve_html("dashboard.html")


# ================================================================
# HEALTH
# ================================================================

@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "llm_mode": settings.LLM_MODE,
        "database": str(settings.DATA_DIR / DBManager.NAME_BD),
    }


# ================================================================
# ЗАПУСК (только для локальной разработки)
# ================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )