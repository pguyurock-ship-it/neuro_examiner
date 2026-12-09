/**
 * Логика для страницы студента.
 */

import { getCurrentUser } from './auth.js';

let currentUser = null;
let studentId = null;
let allSubjects = [];
let myExams = [];

document.addEventListener('DOMContentLoaded', () => {
    const user = getCurrentUser();
    if (!user) { window.location.href = '/'; return; }
    if (user.is_teacher) { window.location.href = '/teacher'; return; }

    currentUser = user;
    studentId = user.id;

    document.getElementById('studentName').textContent = `👨‍🎓 ${user.last_name} ${user.first_name}`;
    document.getElementById('studentAvatar').textContent = `${user.last_name[0]}${user.first_name[0]}`;

    // 1. Сначала грузим данные
    loadData();

    // 2. Параллельно проверяем ключ
    checkLLMKey(user.id);
});

async function checkLLMKey(userId) {
    try {
        const checkRes = await fetch(`/api/auth/check-llm/${userId}`);
        if (!checkRes.ok) return;
        
        const checkData = await checkRes.json();
        
        if (!checkData.configured) {
            openSettingsModal();
            const msg = document.getElementById('llmSettingsMsg');
            if (msg) {
                msg.textContent = '⚠️ API-ключ не настроен. Пожалуйста, введите его.';
                msg.style.color = 'var(--gold-neon)';
            }
        }
    } catch (e) {
        console.warn('Не удалось проверить LLM-ключ:', e);
    }
}

async function loadData() {
    try {
        const subjectsRes = await fetch('/api/subjects');
        if (!subjectsRes.ok) throw new Error('Ошибка загрузки предметов');
        allSubjects = await subjectsRes.json();

        const examsRes = await fetch(`/api/exams/student/${studentId}`);
        if (examsRes.ok) {
            myExams = await examsRes.json();
        } else {
            myExams = [];
        }

        renderSubjects();
        updateStats();
    } catch (error) {
        console.error('Ошибка:', error);
        document.getElementById('subjectsList').innerHTML = `
            <div style="text-align:center; padding:30px; color:var(--pink-neon);">
                ❌ Ошибка загрузки данных: ${error.message}
            </div>
        `;
    }
}

function renderSubjects() {
    const container = document.getElementById('subjectsList');

    if (!allSubjects || allSubjects.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="icon">📚</div>
                <div class="title">Нет доступных предметов</div>
                <div class="sub">Обратитесь к преподавателю для создания предметов</div>
            </div>
        `;
        return;
    }

    let html = '';

    for (const subject of allSubjects) {
        const exam = myExams.find(e => e.subject_id === subject.id);
        const isCompleted = exam && exam.total_score !== null && exam.total_score !== undefined;
        const isInProgress = exam && !isCompleted && (exam.dialog_l_1 || exam.dialog_l_2 || exam.dialog_l_3);

        let statusText = '🚀 Готов к старту';
        let statusClass = 'ready';
        let btnText = '🚀 Начать экзамен';
        let btnClass = '';
        let btnAction = `startExam(${subject.id}, '${subject.name}')`;

        if (isCompleted) {
            statusText = '✅ Завершен';
            statusClass = 'completed';
            btnText = '📖 Результат';
            btnAction = `viewResult(${exam.id})`;
        } else if (isInProgress) {
            statusText = '⏳ В процессе';
            statusClass = 'in-progress';
            btnText = '▶ Продолжить';
            btnClass = 'in-progress';
        }

        html += `
            <div class="subject-card">
                <div class="info">
                    <div class="name">📚 ${subject.name}</div>
                    <div class="details">
                        👨‍🏫 Преподаватель: ID ${subject.teacher_id}
                        <span style="margin:0 8px;">·</span>
                        📅 ${subject.date || 'Не указана'}
                    </div>
                    <div class="levels">
                        <span class="level-tag">Уровень 1</span>
                        <span class="level-tag">Уровень 2</span>
                        <span class="level-tag">Уровень 3</span>
                        ${isCompleted ? `<span style="font-size:0.8rem; color:var(--green-neon); margin-left:8px;">⭐ ${exam.total_score} баллов</span>` : ''}
                    </div>
                </div>
                <div class="actions">
                    <span class="status-badge ${statusClass}">${statusText}</span>
                    <button class="btn-start ${btnClass}" onclick="${btnAction}">
                        ${btnText}
                    </button>
                </div>
            </div>
        `;
    }

    container.innerHTML = html;
}

function updateStats() {
    const completed = myExams.filter(e => e.total_score !== null && e.total_score !== undefined);
    const inProgress = myExams.filter(e =>
        (e.total_score === null || e.total_score === undefined) &&
        (e.dialog_l_1 || e.dialog_l_2 || e.dialog_l_3)
    );

    const avgScore = completed.length > 0
        ? Math.round(completed.reduce((sum, e) => sum + (e.total_score || 0), 0) / completed.length)
        : 0;

    document.getElementById('statAvailable').textContent  = allSubjects.length || 0;
    document.getElementById('statCompleted').textContent  = completed.length;
    document.getElementById('statInProgress').textContent = inProgress.length;
    document.getElementById('statAverage').textContent    = avgScore;
}

window.startExam = async function(subjectId, subjectName) {
    try {
        const btn = event.target;
        btn.textContent = '⏳ Создание...';
        btn.disabled = true;

        const subject = allSubjects.find(s => s.id === subjectId);
        if (!subject) {
            throw new Error('Предмет не найден в списке. Обновите страницу.');
        }

        const response = await fetch('/api/exams/create', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                teacher_id: subject.teacher_id,
                subject_id: subjectId,
                student_id: studentId
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка создания экзамена');
        }

        const data = await response.json();
        window.location.href = `/exam?exam_id=${data.id}`;

    } catch (error) {
        alert(`❌ ${error.message}`);
        console.error('Ошибка:', error);

        const btn = event.target;
        btn.textContent = '🚀 Начать экзамен';
        btn.disabled = false;
    }
};

window.viewResult = function(examId) {
    window.location.href = `/dashboard?type=student&exam_id=${examId}`;
};

// ================================================================
// МОДАЛЬНОЕ ОКНО НАСТРОЕК
// ================================================================

window.openSettingsModal = function() {
    // Очищаем поля перед открытием
    const keyInput = document.getElementById('llmApiKey');
    const urlInput = document.getElementById('llmApiUrl');
    const msg = document.getElementById('llmSettingsMsg');
    
    if (keyInput) keyInput.value = '';
    if (urlInput) urlInput.value = '';
    if (msg) msg.textContent = '';
    
    document.getElementById('settingsModal').style.display = 'flex';
};

window.closeSettingsModal = function() {
    // Очищаем поля и при закрытии
    const keyInput = document.getElementById('llmApiKey');
    const urlInput = document.getElementById('llmApiUrl');
    const msg = document.getElementById('llmSettingsMsg');
    
    if (keyInput) keyInput.value = '';
    if (urlInput) urlInput.value = '';
    if (msg) msg.textContent = '';
    
    document.getElementById('settingsModal').style.display = 'none';
};

window.saveLLMSettings = async function() {
    const apiKeyInput = document.getElementById('llmApiKey');
    const apiUrlInput = document.getElementById('llmApiUrl');
    const msg = document.getElementById('llmSettingsMsg');
    
    const apiKey = apiKeyInput.value.trim();
    const apiUrl = apiUrlInput.value.trim();

    if (!apiKey) {
        msg.textContent = 'Введите ключ';
        msg.style.color = 'var(--pink-neon)';
        return;
    }

    try {
        const res = await fetch(`/api/auth/settings/${currentUser.id}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ api_key: apiKey, api_url: apiUrl })
        });
        if (!res.ok) throw new Error('Ошибка сохранения');
        
        msg.textContent = '✅ Ключи применены (в памяти)';
        msg.style.color = 'var(--green-neon)';
        
        // Очищаем поля сразу после успешного сохранения
        apiKeyInput.value = '';
        apiUrlInput.value = '';
        
        // И закрываем окно через 1.5 секунды
        setTimeout(() => {
            closeSettingsModal();
        }, 1500);
    } catch (e) {
        msg.textContent = '❌ ' + e.message;
        msg.style.color = 'var(--pink-neon)';
    }
};

window.handleLogout = async function() {
    if (currentUser) {
        try {
            await fetch(`/api/auth/settings/${currentUser.id}`, { method: 'DELETE' });
        } catch (e) { console.error(e); }
    }
    localStorage.removeItem('neuro_examiner_user');
    window.location.href = '/';
};