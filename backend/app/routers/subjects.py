"""
Роутер для работы с предметами.
"""

import os
import traceback
from pathlib import Path
from typing import List

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel

from ..config import settings
from ..services import SubjectService
from ..emb_manager import EmbFsManager


router = APIRouter(prefix="/api/subjects", tags=["subjects"])


class SubjectCreate(BaseModel):
    """Схема для создания предмета без файлов (для тестов)."""
    name: str
    description_l_1: str
    description_l_2: str
    description_l_3: str


# ================================================================
# СОЗДАНИЕ ПРЕДМЕТА С ФАЙЛАМИ
# ================================================================

@router.post("/create")
async def create_subject_with_files(
    teacher_id: int = Form(...),
    name: str = Form(...),
    description_l_1: str = Form(...),
    description_l_2: str = Form(...),
    description_l_3: str = Form(...),
    files: List[UploadFile] = File(...)
):
    try:
        if len(files) < 3:
            raise HTTPException(status_code=400, detail="Загрузите минимум 3 файла")

        emb = EmbFsManager(user_id=teacher_id)
        faiss_names = []

        settings.LECTURES_DIR.mkdir(parents=True, exist_ok=True)

        for i, file in enumerate(files[:3]):
            file_path = settings.LECTURES_DIR / f"lecture_{i}_{file.filename}"
            with open(file_path, "wb") as f:
                content = await file.read()
                f.write(content)

            faiss_name = emb.set_bd_faiss(str(file_path))
            faiss_names.append(faiss_name)
            print(f"📄 Файл сохранён: {file_path}")

        subject_service = SubjectService()
        subject_id = subject_service.create_subject(
            teacher_id=teacher_id,
            name=name,
            file_name_faiss_l_1=faiss_names[0],
            description_l_1=description_l_1,
            file_name_faiss_l_2=faiss_names[1],
            description_l_2=description_l_2,
            file_name_faiss_l_3=faiss_names[2],
            description_l_3=description_l_3
        )

        return {
            "id": subject_id,
            "message": f"Предмет '{name}' успешно создан",
            "faiss_indices": faiss_names
        }

    except HTTPException:
        raise
    except Exception as e:
        print("=" * 70)
        print(f"❌ ОШИБКА в create_subject_with_files: {type(e).__name__}: {e}")
        traceback.print_exc()
        print("=" * 70)
        raise HTTPException(status_code=500, detail=f"{type(e).__name__}: {e}")


# ================================================================
# СОЗДАНИЕ ПРЕДМЕТА БЕЗ ФАЙЛОВ (ДЛЯ ТЕСТОВ)
# ================================================================

@router.post("/")
async def create_subject(request: SubjectCreate, teacher_id: int):
    try:
        subject_service = SubjectService()
        emb = EmbFsManager(user_id=teacher_id)

        test_file = settings.DATA_DIR / "temp_subject.txt"
        test_text = f"Учебный материал для предмета: {request.name}"

        with open(test_file, "w", encoding="utf-8") as f:
            f.write(test_text)

        faiss_1 = emb.set_bd_faiss(str(test_file))
        faiss_2 = emb.set_bd_faiss(str(test_file))
        faiss_3 = emb.set_bd_faiss(str(test_file))

        os.remove(test_file)

        subject_id = subject_service.create_subject(
            teacher_id=teacher_id,
            name=request.name,
            file_name_faiss_l_1=faiss_1,
            description_l_1=request.description_l_1,
            file_name_faiss_l_2=faiss_2,
            description_l_2=request.description_l_2,
            file_name_faiss_l_3=faiss_3,
            description_l_3=request.description_l_3
        )

        return {"id": subject_id, "message": "Предмет успешно создан"}

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка сервера: {str(e)}")


# ================================================================
# ПОЛУЧЕНИЕ ПРЕДМЕТОВ
# ================================================================

@router.get("/teacher/{teacher_id}")
async def get_subjects_by_teacher(teacher_id: int):
    try:
        subject_service = SubjectService()
        subjects = subject_service.get_subjects_by_teacher(teacher_id)

        result = []
        for s in subjects:
            result.append({
                "id": s[0] if len(s) > 0 else None,
                "teacher_id": s[1] if len(s) > 1 else None,
                "name": s[2] if len(s) > 2 else "Без названия",
                "file_name_faiss_l_1": s[3] if len(s) > 3 else None,
                "description_l_1": s[4] if len(s) > 4 else None,
                "file_name_faiss_l_2": s[5] if len(s) > 5 else None,
                "description_l_2": s[6] if len(s) > 6 else None,
                "file_name_faiss_l_3": s[7] if len(s) > 7 else None,
                "description_l_3": s[8] if len(s) > 8 else None,
                "date": s[9] if len(s) > 9 else None
            })
        return result

    except Exception as e:
        print(f"❌ Ошибка в get_subjects_by_teacher: {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка сервера: {str(e)}")


@router.get("/{subject_id}")
async def get_subject(subject_id: int):
    try:
        subject_service = SubjectService()
        subject = subject_service.get_subject_by_id(subject_id)

        if not subject:
            raise HTTPException(status_code=404, detail="Предмет не найден")

        return {
            "id": subject[0],
            "teacher_id": subject[1],
            "name": subject[2],
            "file_name_faiss_l_1": subject[3],
            "description_l_1": subject[4],
            "file_name_faiss_l_2": subject[5],
            "description_l_2": subject[6],
            "file_name_faiss_l_3": subject[7],
            "description_l_3": subject[8],
            "date": subject[9] if len(subject) > 9 else None
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка сервера: {str(e)}")


# ★ ДОБАВЛЕН ЭНДПОИНТ БЕЗ СЛЕША, ЧТОБЫ ИЗБЕЖАТЬ 307 REDIRECT
@router.get("")
async def get_all_subjects_no_slash():
    return await get_all_subjects()


@router.get("/")
async def get_all_subjects():
    """Возвращает список всех предметов (краткий формат)."""
    try:
        subject_service = SubjectService()
        subjects = subject_service.get_all_subjects()

        result = []
        for s in subjects:
            result.append({
                "id": s[0] if len(s) > 0 else None,
                "teacher_id": s[1] if len(s) > 1 else None,
                "name": s[2] if len(s) > 2 else "Без названия",
                "date": s[9] if len(s) > 9 else None
            })
        return result

    except Exception as e:
        print(f"❌ Ошибка в get_all_subjects: {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка сервера: {str(e)}")


# ================================================================
# УДАЛЕНИЕ ПРЕДМЕТА
# ================================================================

@router.delete("/{subject_id}")
async def delete_subject(subject_id: int):
    try:
        from ..db_manager import DBManager
        db = DBManager()
        db.delete_row("Subject", "id", subject_id)
        db.close()
        return {"message": f"Предмет {subject_id} удален"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка: {str(e)}")