/**
 * Логика для страницы экзамена.
 * WebSocket-клиент для чата с AI-экзаменатором.
 */

import { getCurrentUser } from './auth.js';


// ================================================================
// ПОЛУЧЕНИЕ ПАРАМЕТРОВ ИЗ URL
// ================================================================

const urlParams = new URLSearchParams(window.location.search);
const EXAM_ID = parseInt(urlParams.get('exam_id'));

// Если exam_id нет — редирект (не открываем чужой экзамен #1)
if (!EXAM_ID || isNaN(EXAM_ID)) {
    window.location.href = '/student';
    throw new Error('exam_id не указан');
}


// ================================================================
// ГЛОБАЛЬНОЕ СОСТОЯНИЕ СТРАНИЦЫ
// ================================================================

let ws = null;
let examFinished = false;
let questionNumber = 0;
let seconds = 0;
let timerInterval = null;

const chatArea      = document.getElementById('chatArea');
const messageInput  = document.getElementById('messageInput');
const sendBtn       = document.getElementById('sendBtn');
const timerEl       = document.getElementById('timer');
const questionBadge = document.getElementById('questionBadge');
const examTitle     = document.getElementById('examTitle');
const examSubject   = document.getElementById('examSubject');


// ================================================================
// ИНИЦИАЛИЗАЦИЯ
// ================================================================

document.addEventListener('DOMContentLoaded', () => {
    const user = getCurrentUser();
    if (!user) {
        window.location.href = '/';
        return;
    }
    loadExamInfo();
});


// ================================================================
// ЗАГРУЗКА ИНФОРМАЦИИ ОБ ЭКЗАМЕНЕ
// ================================================================

async function loadExamInfo() {
    try {
        const response = await fetch(`/api/exams/${EXAM_ID}`);
        if (!response.ok) throw new Error('Экзамен не найден');
        const exam = await response.json();

        const subjResponse = await fetch(`/api/subjects/${exam.subject_id}`);
        const subject = subjResponse.ok ? await subjResponse.json() : null;

        examTitle.textContent = `📝 Экзамен: ${subject ? subject.name : 'Неизвестный предмет'}`;
        examSubject.textContent = `👨‍🏫 Преподаватель: ID ${exam.teacher_id}`;

        if (exam.total_score !== null && exam.total_score !== undefined) {
            addMessage('system', `✅ Этот экзамен уже завершен. Оценка: ${exam.total_score} баллов.`);
            messageInput.disabled = true;
            sendBtn.disabled = true;
            examFinished = true;
            return;
        }

        const dialogs = [exam.dialog_l_1, exam.dialog_l_2, exam.dialog_l_3];
        let hasHistory = false;
        dialogs.forEach(d => {
            if (d) {
                hasHistory = true;
                const lines = d.split('\n').filter(l => l.trim());
                lines.slice(-8).forEach(line => {
                    if (line.includes('Экзаменатор:')) {
                        addMessage('exam', line.replace('Экзаменатор:', '').trim());
                    } else if (line.includes('Студент:')) {
                        addMessage('student', line.replace('Студент:', '').trim());
                    } else if (line.includes('Оценка:')) {
                        const score = parseInt(line.replace(/[^0-9]/g, ''));
                        if (score > 0) addScore(score);
                    }
                });
            }
        });

        if (hasHistory) {
            addMessage('system', '⏳ Продолжаем экзамен...');
        }

        connect();

    } catch (error) {
        console.error('Ошибка:', error);
        addMessage('system', `❌ ${error.message}`);
    }
}


// ================================================================
// WEB SOCKET — динамический wss://
// ================================================================

function connect() {
    const wsProto = location.protocol === 'https:' ? 'wss:' : 'ws:';
    const url = `${wsProto}//${location.host}/api/exams/ws/${EXAM_ID}`;
    ws = new WebSocket(url);

    ws.onopen = () => {
        addMessage('system', '✅ Подключено к экзамену');
        messageInput.disabled = false;
        sendBtn.disabled = false;
        messageInput.focus();
        startTimer();
    };

    ws.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);

            if (data.error) {
                addMessage('system', `❌ ${data.error}`);
                return;
            }

            if (data.question) {
                addMessage('exam', data.question);
                if (data.estimation !== undefined && data.estimation > 0) {
                    addScore(data.estimation);
                }
                if (data.count_question) {
                    questionNumber = data.count_question;
                    questionBadge.textContent = `Вопрос ${questionNumber} из 3`;
                }
                messageInput.disabled = false;
                sendBtn.disabled = false;
                messageInput.focus();
            }

            if (data.end_survey) {
                examFinished = true;
                messageInput.disabled = true;
                sendBtn.disabled = true;
                addMessage('system', '🏁 Экзамен завершен! Спасибо.');
                if (ws) ws.close();
                stopTimer();
            }

        } catch (e) {
            console.error('Ошибка обработки:', e);
        }
    };

    ws.onclose = () => {
        if (!examFinished) {
            addMessage('system', '❌ Соединение потеряно. Перезагрузите страницу.');
        }
        messageInput.disabled = true;
        sendBtn.disabled = true;
    };

    ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        addMessage('system', '❌ Ошибка соединения. Убедитесь, что сервер запущен.');
    };
}


// ================================================================
// ОТПРАВКА СООБЩЕНИЯ
// ================================================================

window.sendMessage = function() {
    const text = messageInput.value.trim();

    if (!text || !ws || ws.readyState !== WebSocket.OPEN || examFinished) {
        return;
    }

    ws.send(JSON.stringify({ answer: text }));
    addMessage('student', text);
    messageInput.value = '';
    messageInput.disabled = true;
    sendBtn.disabled = true;
};


// ================================================================
// ДОБАВЛЕНИЕ СООБЩЕНИЯ — БЕЗ XSS
// ================================================================

function addMessage(type, text) {
    const div = document.createElement('div');
    div.className = `message ${type}`;

    const senderMap = {
        'exam':    '🎓 Экзаменатор',
        'student': '🧑‍🎓 Вы',
        'system':  '📊 Система'
    };

    const senderDiv = document.createElement('div');
    senderDiv.className = 'sender';
    senderDiv.textContent = senderMap[type] || 'Система';

    const textDiv = document.createElement('div');
    textDiv.className = 'text';
    textDiv.textContent = text;   // ← НЕ innerHTML (защита от XSS)

    div.appendChild(senderDiv);
    div.appendChild(textDiv);

    chatArea.appendChild(div);
    chatArea.scrollTop = chatArea.scrollHeight;
}


// ================================================================
// ДОБАВЛЕНИЕ ОЦЕНКИ
// ================================================================

function addScore(score) {
    let className = 'medium';
    let label = 'Требуется доработка';
    if (score >= 87)      { className = 'good';   label = 'Отлично'; }
    else if (score >= 73) { className = 'good';   label = 'Хорошо'; }
    else if (score >= 60) { className = 'medium'; label = 'Удовлетворительно'; }
    else                  { className = 'bad';    label = 'Требуется доработка'; }

    const div = document.createElement('div');
    div.className = 'score-badge';
    div.innerHTML = `<span class="score-badge ${className}">📊 ${score} баллов · ${label}</span>`;
    chatArea.appendChild(div);
    chatArea.scrollTop = chatArea.scrollHeight;
}


// ================================================================
// ТАЙМЕР
// ================================================================

function startTimer() {
    seconds = 0;
    timerInterval = setInterval(() => {
        if (!examFinished) {
            seconds++;
            const mins = String(Math.floor(seconds / 60)).padStart(2, '0');
            const secs = String(seconds % 60).padStart(2, '0');
            timerEl.textContent = `${mins}:${secs}`;
        }
    }, 1000);
}

function stopTimer() {
    if (timerInterval) {
        clearInterval(timerInterval);
        timerInterval = null;
    }
}


// ================================================================
// ОБРАБОТЧИКИ
// ================================================================

messageInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        e.preventDefault();
        window.sendMessage();
    }
});


// ================================================================
// ДОСРОЧНОЕ ЗАВЕРШЕНИЕ
// ================================================================

window.finishExam = function() {
    if (!confirm('Вы уверены, что хотите завершить экзамен досрочно?')) return;
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ answer: 'стоп' }));
        messageInput.disabled = true;
        sendBtn.disabled = true;
    }
};