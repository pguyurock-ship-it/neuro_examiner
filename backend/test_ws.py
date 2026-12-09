"""
Простой тест WebSocket через Python.
"""

import asyncio
import json
import websockets

async def test_exam():
    """Тестирует WebSocket экзамена."""
    uri = "ws://localhost:8000/ws/exam/1"
    
    try:
        async with websockets.connect(uri) as websocket:
            print("✅ Подключен к экзамену")
            print("=" * 60)
            
            # 1. Отправляем "готов"
            print("🧑‍🎓 Студент: готов")
            await websocket.send(json.dumps({"answer": "готов"}))
            
            # 2. Получаем ответ
            response = await websocket.recv()
            data = json.loads(response)
            print(f"🎓 Экзаменатор: {data.get('question', 'Нет вопроса')}")
            
            # 3. Имитируем ответ студента
            print("\n" + "=" * 60)
            print("🧑‍🎓 Введите ответ (или 'стоп' для выхода):")
            
            while True:
                user_input = input("> ")
                
                if user_input.lower() == 'стоп':
                    break
                
                # Отправляем ответ
                await websocket.send(json.dumps({"answer": user_input}))
                
                # Получаем ответ экзаменатора
                response = await websocket.recv()
                data = json.loads(response)
                
                print(f"🎓 Экзаменатор: {data.get('question', '')}")
                
                if data.get('estimation', 0) > 0:
                    print(f"📊 Оценка: {data['estimation']} баллов")
                
                if data.get('end_survey', False):
                    print("🏁 Экзамен завершен!")
                    break
                
    except Exception as e:
        print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    asyncio.run(test_exam())