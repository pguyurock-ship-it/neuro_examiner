from app.emb_manager import EmbFsManager

DIR_FILE_1 = "c:/neuro_examiner/lecture/Этапы.txt"
DIR_FILE_2 = "c:/neuro_examiner/lecture/Лекция Практика.docx"
DIR_FILE_3 = "c:/neuro_examiner/lecture/Лабораторные работы.pdf"

FAISS_HFS_1 = "8c214cef-12ba-423f-81af-5cedf9266af5"
FAISS_HFS_2 = "c259bcc3-c851-47c9-b831-49634150360c"
FAISS_HFS_3 = "b53b9b0e-4b36-4112-a6e2-f34e6c422ef8"

FAISS_PROXY_1 = "f81d395e-087c-4db7-b549-f2df13c1752a"
FAISS_PROXY_2 = "b2a49b38-a282-4eb5-8ced-d149e002fa33"
FAISS_PROXY_3 = "cf4dd72d-3a59-4683-a24d-7f88636f28df"

FAISS_LOCAL_1 = "69f59fda-f92a-48af-ac82-4e7d9aad435f"
FAISS_LOCAL_2 = "43316487-1f9f-4377-afb5-80ab85ae7494"
FAISS_LOCAL_3 = "ae2836c7-ffc9-4250-9a26-c21bfb3291a5"

QUERY_1 = "Оценить правильность временных соотношений"
QUERY_2 = "Правила оптимизации"
QUERY_3 = "Максимальное сопротивление"

# Тестирование экстрагирования текста
def test_extract_test(dir_file: str):
    emb = EmbFsManager()
    _ = emb._extract_text(dir_file)
    print(emb.text)
    return emb.text

# Тестирование деление текста на чанки
def test_chanks(text: str):
    emb = EmbFsManager()
    emb._splitter(text)
    print(emb.chunks)

# Тестирование создание базы знаний ФАИСС
def test_faiss(dir_file: str):
    emb= EmbFsManager()
    file_name_faiss = emb.set_bd_faiss(dir_file)
    return file_name_faiss 

# Тестирование на получение релевантных чанков
def test_relevant(faiss: str, query: str):
    emb = EmbFsManager()
    print(f"Запрос: {query}\n {'-'*120}")
    answer = emb.get_relevant_chunks(faiss, query)    
    print(f"Чанки: {answer}")
    




if __name__ == "__main__":
    #text = test_extract_test(DIR_FILE_1)
    #print('-'*120)
    #test_chanks(text)
    #test_faiss(DIR_FILE_3)  
    faiss = FAISS_LOCAL_3
    query = QUERY_3 
    test_relevant(faiss, query)