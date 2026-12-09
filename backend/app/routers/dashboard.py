"""
Роутер для дашборда (отчеты по экзаменам).
"""

from fastapi import APIRouter, HTTPException

from ..services import DashboardService


router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/teacher/{teacher_id}/{exam_id}")
async def get_teacher_dashboard(teacher_id: int, exam_id: int):
    """
    Получение отчета для преподавателя.
    
    - **teacher_id**: ID преподавателя
    - **exam_id**: ID экзамена
    """
    try:
        dashboard_service = DashboardService()
        result = dashboard_service.info_for_teacher(teacher_id, exam_id)
        return {"report": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка сервера: {str(e)}")


@router.get("/student/{student_id}/{exam_id}")
async def get_student_dashboard(student_id: int, exam_id: int):
    """
    Получение отчета для студента.
    
    - **student_id**: ID студента
    - **exam_id**: ID экзамена
    """
    try:
        dashboard_service = DashboardService()
        result = dashboard_service.info_for_student(exam_id)
        return {"report": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка сервера: {str(e)}")