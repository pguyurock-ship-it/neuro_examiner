import json
from app.services import UserService, SubjectService, ExamService, DashboardService
from app.db_manager import DBManager

FAISS_HFS_1 = "8c214cef-12ba-423f-81af-5cedf9266af5"
FAISS_HFS_2 = "c259bcc3-c851-47c9-b831-49634150360c"
FAISS_HFS_3 = "b53b9b0e-4b36-4112-a6e2-f34e6c422ef8"

FAISS_PROXY_1 = "f81d395e-087c-4db7-b549-f2df13c1752a"
FAISS_PROXY_2 = "b2a49b38-a282-4eb5-8ced-d149e002fa33"
FAISS_PROXY_3 = "cf4dd72d-3a59-4683-a24d-7f88636f28df"

FAISS_LOCAL_1 = "69f59fda-f92a-48af-ac82-4e7d9aad435f"
FAISS_LOCAL_2 = "43316487-1f9f-4377-afb5-80ab85ae7494"
FAISS_LOCAL_3 = "ae2836c7-ffc9-4250-9a26-c21bfb3291a5"

# Тестирование регистрации (UserService)
def test_registrate():
    
    try:
        '''
        user_t_1 = UserService()
        user_t_1.register_user(email="555555@mail.com",
                               password="555555",
                               last_name="Петренко",
                               first_name="Петюня",
                               is_teacher=True,
                               )

        user_s_1 = UserService()
        user_s_1.register_user(email="666666@mail.com",
                               password="666666",
                               last_name="Фоменко",
                               first_name="Федя",
                               is_teacher=False,
                               groupa="24GL1"
                               )
        '''
        user_s_2 = UserService()
        user_s_2.register_user(email="777777@mail.com",
                               password="777777",
                               last_name="Дюжев",
                               first_name="Филл",
                               is_teacher=False,
                               groupa="24ПДм1"
                               )
    except:
        print("Пользователи уже существуют")

    finally:
        table_users =  UserService()
        for use in table_users.get_all_users():
            print(use)    
    
# Тестирование авторезации (UserService)
def test_authenticate():
    techer = {"email": '555555@mail.com', "password": '555555'}
    student = {"email": '777777@mail.com', "password": '777777'}
    try:
        use_1 = UserService()
        print(use_1.authenticate_user(techer["email"], techer["password"]))

        use_2 = UserService()
        print(use_2.authenticate_user(student["email"], student["password"]))
    except:
        print("Неправельный логин или пароль") 

    print('-'*120)
    use = UserService()
    print(use.get_user_by_id(1))

    print('-'*120)
    use = UserService()
    print(use.get_user_by_email('222222@mail.com'))

    
# Тестирование предметов (SubjectService)
def test_subject():
    subject = SubjectService()

    # Создание предметов
    try:
        #fais = [FAISS_HFS_1, FAISS_HFS_2, FAISS_HFS_3]
        #fais = [FAISS_PROXY_1, FAISS_PROXY_2, FAISS_PROXY_3]
        fais = [FAISS_LOCAL_1, FAISS_LOCAL_2, FAISS_LOCAL_3]

        subject.create_subject(teacher_id=3,
                               name="Электротехника",
                               file_name_faiss_l_1=fais[0],
                               description_l_1="Этапы",
                               file_name_faiss_l_2=fais[1],
                               description_l_2="Лекция Практика",
                               file_name_faiss_l_3=fais[2],
                               description_l_3="Лабораторные работы")
        
    except:
        print("Ошибка, студент не может создовать предметы")
    finally:
        subject = SubjectService()

        for subj in subject.get_all_subjects():
            print(subj)

    print('-'*120)
    sub= SubjectService()    
    print("ID предмета 3", sub.get_subject_by_id(3))

    sub= SubjectService()
    print("ID преподавателя 3", sub.get_subjects_by_teacher(3))


# Тестирование создание экзамена (ExamService)
def test_create(teacher_id, subject_id, student_id):
    
    exam = ExamService()
    id_exam = exam.create_exam(teacher_id, subject_id, student_id)
    print(f"Создан экзамен № {id_exam}")

#================================================================
# Удалить диалог
def del_dlg(id_exam: int, dlg: str):
    db = DBManager()
    db.update_row("Exam", 'id', id_exam, {dlg: 'NULL'})
    print(f'Обновлено id_exm = {id_exam} поле {dlg}')

#----------------------------------------------------------------
# Удалить строку
def del_row(id_row: int):
    db = DBManager()
    db.delete_row('dashboard', 'id', id_row)
    print(f'Удалена строка с id = {id_row} успешно!')
#================================================================

# Тестирование чата экзамена (ExamService)
def test_chat(id_exam: int):
    
    # Студент к экзамену ГОТОВ
    QUANTITY_QUESTIIONS = 3   # Количество основных вопросов
    ID_EXAM = id_exam              # ID экзамена

    answer_student = ''
    exit_exam = False
    end_one_question = False

    exam = ExamService()

    for main_question in range(QUANTITY_QUESTIIONS):
        if exit_exam:
             break
             
        additional_question = 0        
        answer_student = ''
        llm_question = ''

        while True:
            print('-'*120) 

            text = exam.chat_exam(ID_EXAM,  main_question + 1, additional_question, llm_question, answer_student)

            text_dict =  json.loads(text)        
            additional_question = int(text_dict['count_question'])        
            end_one_question = text_dict['end_survey']
            
            if end_one_question == True or additional_question >= 3:
                if end_one_question == True: 
                    print(text_dict['new_question'])  
                break             
            
            print(text) 
            llm_question = text_dict['new_question']
            answer_student = input('Ответ студента: ')

            if answer_student == 'стоп':
                exit_exam = True
                break
            print('-'*120)

    print('END!!!') 

# Тестирование завершения экзамена
def test_finish(id_exam: int):
    exam = ExamService()
    text = exam.finish_exam(id_exam)
    print(text)

# Тестирование дашборда для преподавателя
def test_dash_teacher(id_teach: int, id_exam: int):
    dash = DashboardService()
    text = dash.info_for_teacher(id_teach, id_exam)
    print(text)

# Тестирование дашборда для студента
def test_dash_student(id_exam: int):
   dash = DashboardService()   
   text = dash.info_for_student(id_exam)
   print(text)

    



if __name__ == "__main__":
    #test_registrate() 
    #test_authenticate()
    #test_subject()
    #test_create(5, 5, 2)
    
    #test_chat(31)    
    '''
    my_list = [31, 32, 33, 34]  
    for i in my_list:
        del_dlg(i, "dialog_l_1")
        del_dlg(i, "dialog_l_2")
        del_dlg(i, "dialog_l_3")
    '''

    test_finish(31)
    #del_row(1)

    #test_dash_teacher(1, 13)

    #test_dash_student(31)       