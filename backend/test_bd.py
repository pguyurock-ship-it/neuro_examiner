"""
Скрипт для тестирования LLM.

Проверяет:
    1. Работоспособность подключения к LLM
    2. Генерацию вопроса и эталонного ответа
    3. Формат JSON ответа
"""




from app.db_manager import DBManager
from app.schemas import User, Subject, Exam


# Тестируем создание базы данных
def test_creat_db():
    db = DBManager()
    db.create_db()

# Тестируем Добавление пользовтелей
def test_add_users():
    user_t_1 = User(email="111111@mail.com",
                    password_hash="111111",
                    first_name="Иванов",
                    last_name="Иван",
                    is_teacher=True,
                    groupa=None)

    user_s_1 = User(email="222222@mail.com",
                        password_hash="222222",
                        first_name="Сидоров",
                        last_name="Сидр",
                        is_teacher=False,
                        groupa="26ПД1")

    user_t_2 = User(email="333333@mail.com",
                        password_hash="333333",
                        first_name="Петров",
                        last_name="Петр",
                        is_teacher=True,
                        groupa=None)
    
    user_s_2 = User(email="444444@mail.com",
                    password_hash="444444",
                    first_name="Семенов",
                    last_name="Семен",
                    is_teacher=False,
                    groupa="24ПДм1")

    users = [user_t_1, user_s_1, user_t_2, user_s_2]
    
    
    db = DBManager()
    for use in users:
        db.add_data("Users", use)
    db.close

# Тестируем добавление предметов
def test_add_subject():
    subject_1 = Subject(teacher_id= 1,
                        name='Проектирование ЭКБ',
                        file_name_faiss_l_1="1111",
                        description_l_1="Основы проектирования ЭКБ",
                        file_name_faiss_l_2="22222222",
                        description_l_2="Классификация ИС",
                        file_name_faiss_l_3="333333",
                        description_l_3="Электрический ток",
                        )
    
    subject_2 = Subject(teacher_id= 3,
                        name='Микроэлектроника',
                        file_name_faiss_l_1="3333",
                        description_l_1="ИС",
                        file_name_faiss_l_2="44444",
                        description_l_2="БИС",
                        file_name_faiss_l_3="333333",
                        description_l_3="Логические функции",
                        )

    subjects = [subject_1, subject_2, subject_2, subject_1]    
    
    db = DBManager()
    for subj in subjects:
        db.add_data("Subject", subj)
    db.close


# Тестируем получение данных из таблицы
def test_get_data():
    db = DBManager()
    data_use = db.get_all_tablica('Users')
    data_subj = db.get_all_tablica('Subject')
    data_exam = db.get_all_tablica('Exam')

    print(data_use)
    print('-'*120)

    print(data_subj)
    print('-'*120)

    print(data_exam)
    print('='*120)
    db.close


# Тестируем получение строки из таблицы по параметру
def test_get_row():
    db = DBManager()
    row_1 = db.get_row_tablica('Users', 'last_name', 'Иван')
    row_2 = db.get_row_tablica('Users', 'last_name', 'Sergey')

    print(row_1)
    print('-'*120)
    print(row_2)
    print('='*120)
    db.close


# Тестируем получение строки из таблицы по параметру
def test_is_table():
    db = DBManager()
    is_table_1 = db.table_exists("Users")
    print(is_table_1) 
    print('-'*120)

    is_table_2 = db.table_exists("Tablica_NONE") 
    print(is_table_2)
    print('='*120)
    db.close


# Тестируем обновление строки и удалеения
def test_upd_del_row():
    db = DBManager()
    data_use = db.get_all_tablica('Users')
    print(data_use)
    print('-'*120)

    txt_passw = db.hash("11111")
    db.update_row('Users', 'id', 1, {"password_hash": txt_passw})
    print(data_use)
    print('-'*120)

    db.delete_row('Users', 'id', 4)
    print(data_use)
    print('='*120)
    db.close

if __name__ == "__main__":
    #test_creat_db()
    #test_add_users()
    #test_add_subject()
    #test_get_data()
    #test_get_row()
    #test_is_table()
    test_upd_del_row()
    
    

     
    
