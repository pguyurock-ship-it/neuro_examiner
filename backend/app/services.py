"""
Модуль бизнес-логики приложения.

Содержит сервисы:
    - UserService      — работа с пользователями
    - SubjectService   — работа с предметами
    - ExamService      — работа с экзаменами
    - DashboardService — работа с отчётами

Ключевые принципы:
    ┌─────────────────────────────────────────────────────────┐
    │ LLM-методы возвращают JSON-СТРОКУ.                      │
    │ Сервисы парсят её через safe_parse → получают dict.     │
    │ Все поля — через .get('key', default).                  │
    │ Числа — через safe_int. Строки — через safe_str.        │
    │ БД НЕ закрывается внутри методов — только в WebSocket.  │
    └─────────────────────────────────────────────────────────┘
"""

import json                                     # Работа с JSON
from typing import Optional, List, Tuple        # Аннотации типов

from .db_manager import DBManager               # Менеджер БД
from .emb_manager import EmbFsManager           # Менеджер эмбеддингов/FAISS
from .llm_manager import LLMManager             # Менеджер LLM
from .schemas import User, Subject, Exam, Dashboard  # Pydantic-схемы
from .utils import safe_parse, safe_int, safe_str    # Утилиты безопасности


# ================================================================
# СЕРВИС ПОЛЬЗОВАТЕЛЕЙ
# ================================================================

class UserService:
    """Сервис для работы с пользователями."""

    def __init__(self):
        self.db = DBManager()

    def register_user(self, email: str, password: str, last_name: str,
                      first_name: str, is_teacher: bool = False,
                      groupa: Optional[str] = None) -> int:
        existing = self.db.get_row_tablica("Users", "email", email)
        if existing:
            raise ValueError(f"Пользователь с email {email} уже существует")

        password_hash = DBManager.hash(password)

        user_data = User(
            email=email,
            password_hash=password_hash,
            last_name=last_name,
            first_name=first_name,
            is_teacher=is_teacher,
            groupa=groupa
        )

        user_id = self.db.add_data("Users", user_data)
        return user_id

    def authenticate_user(self, email: str, password: str) -> dict:
        user = self.db.get_row_tablica("Users", "email", email)
        if not user:
            raise ValueError(f"Пользователь с email {email} не найден")

        password_hash = DBManager.hash(password)
        if user[2] != password_hash:
            raise ValueError("Неверный пароль")

        return {
            "id": user[0],
            "email": user[1],
            "last_name": user[3],
            "first_name": user[4],
            "is_teacher": bool(user[5]),
            "groupa": user[6],
            "created_at": user[7]
        }

    def get_user_by_id(self, user_id: int) -> Optional[Tuple]:
        return self.db.get_row_tablica("Users", "id", str(user_id))

    def get_user_by_email(self, email: str) -> Optional[Tuple]:
        return self.db.get_row_tablica("Users", "email", email)

    def get_all_users(self) -> List[Tuple]:
        return self.db.get_all_tablica("Users")


# ================================================================
# СЕРВИС ПРЕДМЕТОВ
# ================================================================

class SubjectService:
    """Сервис для работы с предметами."""

    def __init__(self):
        self.db = DBManager()
        # Убрали self.rag = EmbFsManager() — он не нужен для чтения

    def create_subject(self, teacher_id: int, name: str,
                       file_name_faiss_l_1: str, description_l_1: str,
                       file_name_faiss_l_2: str, description_l_2: str,
                       file_name_faiss_l_3: str, description_l_3: str) -> int:
        teacher = self.db.get_row_tablica("Users", "id", str(teacher_id))
        if not teacher or not teacher[5]:
            raise ValueError(f"Пользователь с ID {teacher_id} не найден или не является учителем")

        subject_data = Subject(
            teacher_id=teacher_id,
            name=name,
            file_name_faiss_l_1=file_name_faiss_l_1,
            description_l_1=description_l_1,
            file_name_faiss_l_2=file_name_faiss_l_2,
            description_l_2=description_l_2,
            file_name_faiss_l_3=file_name_faiss_l_3,
            description_l_3=description_l_3
        )

        subject_id = self.db.add_data("Subject", subject_data)
        return subject_id

    def get_subject_by_id(self, subject_id: int) -> Optional[Tuple]:
        return self.db.get_row_tablica("Subject", "id", str(subject_id))

    def get_subjects_by_teacher(self, teacher_id: int) -> List[Tuple]:
        all_subjects = self.db.get_all_tablica("Subject")
        return [s for s in all_subjects if s[1] == teacher_id]

    def get_all_subjects(self) -> List[Tuple]:
        return self.db.get_all_tablica("Subject")
    

# ================================================================
# СЕРВИС ЭКЗАМЕНОВ
# ================================================================

class ExamService:
    """Сервис для работы с экзаменами."""

    def __init__(self):
        self.db = DBManager()
        # Убрали self.rag и self.llm из __init__ — они создаются динамически

    def create_exam(self, teacher_id: int, subject_id: int, student_id: int) -> int:
        teacher = self.db.get_row_tablica("Users", "id", str(teacher_id))
        student = self.db.get_row_tablica("Users", "id", str(student_id))
        subject = self.db.get_row_tablica("Subject", "id", str(subject_id))

        if not teacher or not teacher[5]:
            return -2
        if not student or student[5]:
            return -3
        if not subject:
            return -4

        file_name_faiss = [subject[3], subject[5], subject[7]]
        query = [subject[4], subject[6], subject[8]]

        questions = []
        answers = []

        # ★ СОЗДАЕМ EmbFsManager И LLMManager С КЛЮЧАМИ ПРЕПОДАВАТЕЛЯ
        self.rag = EmbFsManager(user_id=student_id)
        self.llm = LLMManager(user_id=student_id)

        for i in range(len(file_name_faiss)):
            fragments = self.rag.get_relevant_chunks(file_name_faiss[i], query[i])
            raw = self.llm.agent_questions(fragments)

            parsed = safe_parse(raw, default={
                "question": "Не удалось сгенерировать вопрос",
                "answer": "Не удалось сгенерировать эталонный ответ"
            })

            questions.append(safe_str(parsed.get('question'), 'Нет вопроса'))
            answers.append(safe_str(parsed.get('answer'), 'Нет эталона'))

        questions_str = json.dumps(questions, ensure_ascii=False)
        answers_str = json.dumps(answers, ensure_ascii=False)

        exam_data = Exam(
            teacher_id=teacher_id,
            subject_id=subject_id,
            student_id=student_id,
            questions=questions_str,
            etalons_answer=answers_str
        )

        exam_id = self.db.add_data('Exam', exam_data)
        return exam_id

    
    def get_exam_by_id(self, exam_id: int) -> Optional[Tuple]:
        return self.db.get_row_tablica("Exam", "id", str(exam_id))

    def get_exams_by_student(self, student_id: int) -> List[Tuple]:
        all_exams = self.db.get_all_tablica("Exam")
        return [e for e in all_exams if e[3] == student_id]

    def get_exams_by_teacher(self, teacher_id: int) -> List[Tuple]:
        all_exams = self.db.get_all_tablica("Exam")
        return [e for e in all_exams if e[1] == teacher_id]

    def update_dialog(self, exam_id: int, question_number: int, dialog: str):
        question_number = max(1, min(3, question_number))
        field_map = {1: "dialog_l_1", 2: "dialog_l_2", 3: "dialog_l_3"}
        field = field_map.get(question_number)
        if not field:
            raise ValueError("Номер вопроса должен быть 1, 2 или 3")
        self.db.update_row("Exam", "id", exam_id, {field: dialog})

    def update_score(self, exam_id: int, question_number: int, score: int):
        question_number = max(1, min(4, question_number))
        field_map = {1: "score_l_1", 2: "score_l_2", 3: "score_l_3", 4: "total_score"}
        field = field_map.get(question_number)
        if not field:
            return
        self.db.update_row("Exam", "id", exam_id, {field: score})

    def chat_exam(self, exam_id: int, main_question: int,
                  additional_question: int, llm_question: str,
                  student_message: str) -> str:
        exam = self.get_exam_by_id(exam_id)
        if not exam:
            return json.dumps({"error": f"Экзамен с ID {exam_id} не найден", "end_survey": True}, ensure_ascii=False)

        additional_question = max(1, min(3, additional_question))
        current_score = 0

        try:
            questions_list = json.loads(exam[4])
        except (json.JSONDecodeError, TypeError):
            questions_list = []

        question = questions_list[main_question - 1] if main_question <= len(questions_list) else "Нет вопроса"

        try:
            answer_list = json.loads(exam[5])
        except (json.JSONDecodeError, TypeError):
            answer_list = []

        etalon_answer = answer_list[main_question - 1] if main_question <= len(answer_list) else "Нет эталона"

        dialog = exam[5 + main_question]

        # ★ ИНИЦИАЛИЗИРУЕМ LLM С КЛЮЧАМИ СТУДЕНТА
        self.llm = LLMManager(user_id=exam[3])
        raw = self.llm.agents_exem(additional_question, llm_question, student_message, dialog)

        txt_dict = safe_parse(raw, default={
            "new_question": "Извините, произошла техническая ошибка.",
            "count_question": additional_question,
            "estimation": 0,
            "dialog": "",
            "report": "",
            "end_survey": True,
            "error": "Невалидный ответ LLM"
        })

        if dialog is None or dialog in ('', 'NULL', 'NaN'):
            dialog = (                
                f'Основной вопрос: {question}\n'
                f'Эталонный ответ: {etalon_answer}\n'
                f'{"-" * 95}\n'
            )
        else:
            dialog_part = safe_str(txt_dict.get('dialog'), '')
            dialog = dialog + dialog_part + '\n'
            current_score = safe_int(txt_dict.get('estimation'), 0)

        self.update_dialog(exam_id, main_question, dialog)
        self.update_score(exam_id, main_question, current_score)

        return json.dumps(txt_dict, ensure_ascii=False)

    def finish_exam(self, exam_id: int) -> str:
        exam = self.get_exam_by_id(exam_id)
        if not exam:
            raise ValueError(f"Экзамен с ID {exam_id} не найден")

        id_student = exam[3]
        user_student = self.db.get_row_tablica("Users", "id", id_student)
        if not user_student:
            raise ValueError(f"Студент с ID {id_student} не найден")

        name = f"{user_student[3]} {user_student[4]}"

        dialogs = []
        for i in range(6, 9):
            if exam[i]:
                dialogs.append(f"{name}\n{exam[i]}")
            else:
                dialogs.append(f"{name}\nДиалог отсутствует")

        reports = []
        
        # ★ ИНИЦИАЛИЗИРУЕМ LLM С КЛЮЧАМИ СТУДЕНТА (для отчетов)
        self.llm = LLMManager(user_id=id_student)

        for dlg in dialogs:
            raw = self.llm.agent_finish(dlg)
            parsed = safe_parse(raw, default={
                "report": "Не удалось сформировать отчёт",
                "student_name": name,
                "date": "",
                "total_score": 0,
                "grade": "нет",
                "verdict": "не сдал",
                "recommendations": "Рекомендации отсутствуют"
            })
            reports.append(parsed)

        recommendations = []

        for report_dict in reports:
            rec_value = report_dict.get('recommendations')
            if isinstance(rec_value, dict):
                rec_str = json.dumps(rec_value, ensure_ascii=False)
            elif isinstance(rec_value, list):
                rec_str = "\n".join(str(x) for x in rec_value)
            elif isinstance(rec_value, str):
                rec_str = rec_value
            else:
                rec_str = str(rec_value) if rec_value else 'Рекомендации отсутствуют'

            dashboard_data = Dashboard(
                teacher_id=exam[1],
                student_id=exam[3],
                exam_id=exam_id,
                report=json.dumps(report_dict, ensure_ascii=False),
                total_score=safe_int(report_dict.get('total_score'), 0),
                grade=safe_str(report_dict.get('grade'), 'нет'),
                verdict=safe_str(report_dict.get('verdict'), 'не сдал'),
                recommendation=rec_str
            )

            self.db.add_data("Dashboard", dashboard_data)
            recommendations.append(rec_str)

        score_l_1 = exam[9] or 0
        score_l_2 = exam[10] or 0
        score_l_3 = exam[11] or 0

        scores = [s for s in [score_l_1, score_l_2, score_l_3] if s > 0]

        if scores:
            total_score_db = safe_int(sum(scores) / len(scores))
        else:
            total_score_db = 0

        print(f"🔍 score_l_1={score_l_1}, score_l_2={score_l_2}, score_l_3={score_l_3}")
        print(f"🔍 Итоговый балл: {total_score_db}")

        self.db.update_row('Exam', 'id', exam_id, {'total_score': total_score_db})

        text = '\n'.join(recommendations)

        system = '''Ты специалист методист по преподаванию специальных дисциплин с десятилетним стажем.
        Твоя задача сформулировать рекомендации для  студента не более 100 слов. 
        Тебе запрещено: приветствовать, делать разметку маркдаун.
        Должно быть только текст с четкими рекомендациями по изучению материала'''

        query = (
            f'Вот коментарии по каждому вопросу {text} '
            f'на основе этих рекомендаций сделай итоговую рекомендацию для студента.'
        )

        recommendations_db = self.llm._answer(system, query)

        if not recommendations_db or 'error' in recommendations_db[:50]:
            recommendations_db = "Рекомендации отсутствуют"

        self.db.update_row('Exam', 'id', exam_id, {
            'recommendation': recommendations_db
        })

        return "Экзамен закончен, результаты переданы преподавателю."


# ================================================================
# СЕРВИС ДАШБОРДА
# ================================================================

class DashboardService:
    """Сервис для работы с отчётами."""

    def __init__(self):
        self.db = DBManager()
        self.llm = None  # Будем создавать с нужным user_id

    def _format_report(self, report_dict: dict) -> str:
        # ... (этот метод можно оставить как есть, он не используется в текущей логике info_for_teacher)
        pass

    def info_for_teacher(self, teacher_id: int, exam_id: int) -> str:
        all_dash = self.db.get_all_tablica("Dashboard")
        teacher_dash = [e for e in all_dash if (e[1] == teacher_id) and (e[3] == exam_id)]

        report = []

        system = '''
        Ты специалист по парсингу JSON-строк с 10 летним стажем.
        Твоя задача из JSON-строки получить текст по шаблону.
        Если какие-то данных нет, то в текстовую область ставь "нет", а в численную область ставь 0.
        Если вообще отсутствует JSON-строка, выведи сообщение "Данного экзамена не существует"
        Выведи только текст по шаблону или сообщение "Данного экзамена не существует".
        '''

        shablon = '''
            1. ОБЩАЯ ИНФОРМАЦИЯ
                  - Дата экзамена: {text_dict['общая_информация']['дата_и_время_экзамена']}
                  - Продолжительность: {text_dict['общая_информация']['продолжительность_экзамена']}
                  - Основной вопрос: {text_dict['общая_информация']['основной_вопрос']}
                  - Количество заданных вопросов: {text_dict['общая_информация']['количество_заданных_вопросов']}

            2. ОЦЕНКА ЗНАНИЙ
                  - Итоговая оценка: {text_dict['оценка_знаний']['итоговая_оценка']}
                  - Процент правильных ответов: {text_dict['оценка_знаний']['процент_правильных_ответов']}
                  - Сравнение с эталонным ответом: {text_dict['оценка_знаний']['сравнение_с_эталонным_ответом']}

            3. СИЛЬНЫЕ СТОРОНЫ СТУДЕНТА
                  - Что студент знает хорошо: {text_dict['сильные_стороны_студента']['что_студент_знает_хорошо']}
                  - Где показал глубокое понимание: {text_dict['сильные_стороны_студента']['где_показал_глубокое_понимание']}
                  - Примеры из диалога: {text_dict['сильные_стороны_студента']['примеры_из_диалога']}

            4. СЛАБЫЕ СТОРОНЫ И ПРОБЕЛЫ
                  - Какие темы усвоены плохо: {text_dict['слабые_стороны_и_пробелы']['какие_темы_усвоены_плохо']}
                  - Где ответы были поверхностными или неверными: {text_dict['слабые_стороны_и_пробелы']['где_ответы_были_поверхностными_или_неверными']}
                  - Примеры из диалога: {text_dict['слабые_стороны_и_пробелы']['примеры_из_диалога']}

            5. РЕКОМЕНДАЦИИ
                  - Какие темы повторить: {text_dict['рекомендации']['какие_темы_повторить']}
                  - Какие источники использовать: {text_dict['рекомендации']['какие_источники_использовать']}
                  - Как улучшить понимание материала: {text_dict['рекомендации']['как_улучшить_понимание_материала']}

            6. ВЫВОД
                  - Краткое резюме по студенту: {text_dict['вывод']['краткое_резюме_по_студенту']}
                  - Вердикт: {text_dict['вывод']['вердикт']}
        '''

        student = 'Студент не найден'

        # ★ ИНИЦИАЛИЗИРУЕМ LLM С КЛЮЧАМИ ПРЕПОДАВАТЕЛЯ
        self.llm = LLMManager(user_id=teacher_id)

        for txt in teacher_dash:
            student_row = self.db.get_row_tablica('Users', 'ID', str(txt[2]))
            if student_row:
                student = (
                    f'Студент: {str.upper(student_row[3])} '
                    f'{str.upper(student_row[4])}, '
                    f'группа {student_row[6]}.'
                )

            text_dict = txt[4]
            query = (
                f'Вот шаблон {shablon}. '
                f'Вот JSON-строка {text_dict}. '
                f'Выполни парсинг и сделай текст по шаблону.'
            )

            report_text = self.llm._answer(system, query, '')
            report_text = report_text + '\n' + f"{'=' * 95}"
            report.append(report_text)

        raport = student + '\n' + '\n'.join(report)
        return raport

    def info_for_student(self, exam_id: int) -> str:
        exam = self.db.get_row_tablica("Exam", "id", str(exam_id))

        if not exam:
            return "Экзамен не найден"

        text = "Диалоги:\n"
        sep = "=" * 95

        dialogs = [exam[6], exam[7], exam[8]]
        recommendation = exam[13]
        total_score = exam[12] or 0

        for dlg in dialogs:
            if dlg:
                text += f"{dlg}\n"
                text += f"{sep}\n\n"

        text += f"Рекомендации: {recommendation}\n"
        text += f"Итоговая оценка: {total_score}."
        return text