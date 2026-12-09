"""
Пакет роутеров FastAPI.
"""

from .auth import router as auth_router
from .subjects import router as subjects_router
from .exams import router as exams_router
from .dashboard import router as dashboard_router