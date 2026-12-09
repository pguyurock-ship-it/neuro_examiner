"""
Роутер для работы с экзаменами.

Отвечает за:
    - создание экзамена (POST /api/exams/create)
    - получение экзаменов по студенту / преподавателю / предмету
    - получение одного экзамена по ID
    - удаление экзамена
    - WebSocket-сессию прохождения экзамена

Ключевой контракт:
    ┌─────────────────────────────────────────────────────────┐
    │ chat_exam() возвращает JSON-СТРОКУ.                     │
    │ WebSocket парсит её через safe_parse → dict.            │
    │ Все поля — через .get('key', default).                  │
    │ Числа — через safe_int.                                 │
    └─────────────────────────────────────────────────────────┘
"""

import json
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from ..services import ExamService, SubjectService, UserService
from ..utils import safe_parse, safe_int


# ================================================================
# ИНИЦИАЛИЗАЦИЯ РОУТЕРА
# ================================================================

router = APIRouter(prefix="/api/exams", tags=["exams"])


# ================================================================
# PYDANTIC-СХЕМЫ
# ================================================================

class ExamCreate(BaseModel):
    """Схема запроса на создание экзамена."""
    teacher_id: int
    subject_id: int
    student_id: int


# ================================================================
# REST-ЭНДПОИНТЫ
# ================================================================

@router.post("/create")
async def create_exam(request: ExamCreate):
    """
    Создаёт новый экзамен.
    """
    try:
        exam_service = ExamService()

        exam_id = exam_service.create_exam(
            teacher_id=request.teacher_id,
            subject_id=request.subject_id,
            student_id=request.student_id
        )

        if exam_id < 0:
            error_map = {
                -2: "Преподаватель не найден или не является учителем",
                -3: "Студент не найден или не является студентом",
                -4: "Предмет не найден"
            }
            raise HTTPException(
                status_code=400,
                detail=error_map.get(exam_id, "Неизвестная ошибка")
            )

        return {"id": exam_id, "message": "Экзамен успешно создан"}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка сервера: {str(e)}")


@router.get("/student/{student_id}")
async def get_exams_by_student(student_id: int):
    """Возвращает список экзаменов студента."""
    try:
        exam_service = ExamService()
        exams = exam_service.get_exams_by_student(student_id)

        subject_service = SubjectService()

        result = []
        for e in exams:
            subject = subject_service.get_subject_by_id(e[2])

            try:
                questions = json.loads(e[4]) if e[4] else []
            except (json.JSONDecodeError, TypeError):
                questions = []

            result.append({
                "id": e[0],
                "teacher_id": e[1],
                "subject_id": e[2],
                "subject_name": subject[2] if subject else "Неизвестно",
                "student_id": e[3],
                "questions": questions,
                "dialog_l_1": e[6],
                "dialog_l_2": e[7],
                "dialog_l_3": e[8],
                "score_l_1": e[9],
                "score_l_2": e[10],
                "score_l_3": e[11],
                "total_score": e[12],
                "date": e[14]
            })
        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка сервера: {str(e)}")


@router.get("/teacher/{teacher_id}")
async def get_exams_by_teacher(teacher_id: int):
    """Возвращает список экзаменов преподавателя (с ФИО студентов)."""
    try:
        exam_service = ExamService()
        subject_service = SubjectService()
        user_service = UserService()

        exams = exam_service.get_exams_by_teacher(teacher_id)
        result = []
        for e in exams:
            subject = subject_service.get_subject_by_id(e[2])
            student = user_service.get_user_by_id(e[3])
            
            student_name = f"{student[3]} {student[4]}" if student else f"Студент #{e[3]}"

            result.append({
                "id": e[0],
                "teacher_id": e[1],
                "subject_id": e[2],
                "subject_name": subject[2] if subject else "Неизвестно",
                "student_id": e[3],
                "student_name": student_name,   # ← ДОБАВИЛИ
                "total_score": e[12],
                "date": e[14]
            })
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка сервера: {str(e)}")

@router.get("/subject/{subject_id}")
async def get_exams_by_subject(subject_id: int):
    """Возвращает список экзаменов по предмету."""
    try:
        exam_service = ExamService()
        all_exams = exam_service.db.get_all_tablica("Exam")
        subject_exams = [e for e in all_exams if e[2] == subject_id]

        result = []
        for e in subject_exams:
            result.append({
                "id": e[0],
                "teacher_id": e[1],
                "subject_id": e[2],
                "student_id": e[3],
                "total_score": e[12],
                "date": e[14]
            })
        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка: {str(e)}")


@router.get("/{exam_id}")
async def get_exam(exam_id: int):
    """
    Возвращает данные одного экзамена по ID.
    ВНИМАНИЕ: etalons_answer НЕ возвращается (защита от утечки эталонов студенту).
    """
    try:
        exam_service = ExamService()
        exam = exam_service.get_exam_by_id(exam_id)

        if not exam:
            raise HTTPException(status_code=404, detail="Экзамен не найден")

        try:
            questions = json.loads(exam[4]) if exam[4] else []
        except (json.JSONDecodeError, TypeError):
            questions = []

        return {
            "id": exam[0],
            "teacher_id": exam[1],
            "subject_id": exam[2],
            "student_id": exam[3],
            "questions": questions,
            # "etalons_answer": etalons,   ← УБРАНО: эталоны только для препода
            "dialog_l_1": exam[6],
            "dialog_l_2": exam[7],
            "dialog_l_3": exam[8],
            "score_l_1": exam[9],
            "score_l_2": exam[10],
            "score_l_3": exam[11],
            "total_score": exam[12],
            "recommendation": exam[13],
            "date": exam[14]
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка сервера: {str(e)}")


@router.delete("/{exam_id}")
async def delete_exam(exam_id: int):
    """Удаляет экзамен по ID."""
    try:
        from ..db_manager import DBManager
        db = DBManager()
        db.delete_row("Exam", "id", exam_id)
        db.close()
        return {"message": f"Экзамен {exam_id} удален"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка: {str(e)}")


# ================================================================
# WEB SOCKET ДЛЯ ЭКЗАМЕНА
# ================================================================

@router.websocket("/ws/{exam_id}")
async def exam_websocket(websocket: WebSocket, exam_id: int):
    """
    WebSocket-сессия прохождения экзамена.

    Протокол:
        Клиент → Сервер: {"answer": "текст ответа студента"}
        Сервер → Клиент: {"question": "...", ...} или
                         {"question": "...", "end_survey": true}
    """
    await websocket.accept()
    print(f"🔌 WebSocket подключен к экзамену {exam_id}")

    exam_service = ExamService()
    exam = exam_service.get_exam_by_id(exam_id)

    if not exam:
        await websocket.send_text(json.dumps({"error": "Экзамен не найден"}))
        await websocket.close()
        return

    QUESTIONS = 3
    id_exam = exam[0]
    exit_exam = False

    try:
        for i in range(QUESTIONS):
            if exit_exam:
                break

            is_finished = False
            additional_question = 0
            llm_question = ''
            student_answer = ''

            while True:
                raw = exam_service.chat_exam(
                    id_exam, i + 1, additional_question,
                    llm_question, student_answer
                )

                llm_json = safe_parse(raw, default={
                    "error": "Невалидный ответ LLM",
                    "end_survey": True,
                    "count_question": additional_question,
                    "new_question": "",
                    "dialog": ""
                })

                if 'error' in llm_json:
                    print(f"❌ Ошибка LLM: {llm_json['error']}")
                    await websocket.send_text(json.dumps({
                        "question": "Извините, произошла техническая ошибка.",
                        "end_survey": True
                    }))
                    exit_exam = True
                    break

                is_finished = llm_json.get('end_survey', False)
                additional_question = safe_int(
                    llm_json.get('count_question'), additional_question
                )
                new_question = llm_json.get('new_question', '')

                if is_finished or additional_question > 3:
                    await websocket.send_text(json.dumps({
                        "question": new_question or "Опрос по данному вопросу завершен",
                        "count_question": i + 1,
                        "estimation": safe_int(llm_json.get('estimation'), 0)
                    }, ensure_ascii=False))                    
                    break

                await websocket.send_text(json.dumps({
                    "question": new_question or "Произошла техническая ошибка"
                }))

                raw_answer = await websocket.receive_text()

                try:
                    answer_data = json.loads(raw_answer)
                    answer = answer_data.get('answer', '').strip()
                except (json.JSONDecodeError, TypeError):
                    answer = raw_answer.strip()

                if answer.lower() in ('stop', 'стоп'):
                    exit_exam = True
                    break

                student_answer = 'Ответ студента: ' + answer
                llm_question = new_question

        text = exam_service.finish_exam(id_exam)

        await websocket.send_text(json.dumps({
            "question": text or "Экзамен завершён.",
            "end_survey": True
        }))

    except WebSocketDisconnect:
        print(f"❌ Студент отключился от экзамена {exam_id}")

    finally:
        exam_service.db.close()
        print(f"🔌 WebSocket отключен от экзамена {exam_id}")