/**
 * Логика для страницы преподавателя.
 */

import { getCurrentUser } from './auth.js';

let currentUser = null;
let teacherId = null;

document.addEventListener('DOMContentLoaded', () => {
    const user = getCurrentUser();
    if (!user) { window.location.href = '/'; return; }
    if (!user.is_teacher) { window.location.href = '/student'; return; }

    currentUser = user;
    teacherId = user.id;

    document.getElementById('teacherName').textContent = `👨‍🏫 ${user.last_name} ${user.first_name}`;
    document.getElementById('teacherAvatar').textContent = `${user.last_name[0]}${user.first_name[0]}`;

    // 1. Сначала грузим данные (это не зависит от ключей)
    loadData();

    // 2. Параллельно проверяем наличие ключа (не блокируя загрузку)
    checkLLMKey(user.id);
});

async function checkLLMKey(userId) {
    try {
        const checkRes = await fetch(`/api/auth/check-llm/${userId}`);
        if (!checkRes.ok) return; // Если эндпоинт не отвечает — просто игнорируем
        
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
        // Не ломаем страницу — просто не показываем окно
    }
}

async function loadData() {
    const container = document.getElementById('subjectsList');
    container.innerHTML = `<div style="text-align:center; padding:30px; color:var(--text-secondary);">⏳ Загрузка...</div>`;

    try {
        const subjRes = await fetch(`/api/subjects/teacher/${teacherId}`);
        if (!subjRes.ok) throw new Error('Ошибка загрузки предметов');
        const subjects = await subjRes.json();

        const examRes = await fetch(`/api/exams/teacher/${teacherId}`);
        const exams = examRes.ok ? await examRes.json() : [];

        renderSubjects(subjects, exams);
    } catch (error) {
        console.error('Ошибка:', error);
        container.innerHTML = `
            <div style="text-align:center; padding:30px; color:var(--pink-neon);">
                ❌ Ошибка загрузки данных: ${error.message}
            </div>
        `;
    }
}

function renderSubjects(subjects, exams) {
    const container = document.getElementById('subjectsList');

    if (!subjects || subjects.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="icon">📚</div>
                <div class="title">У вас пока нет созданных предметов</div>
                <div class="sub">Создайте новый предмет выше</div>
            </div>
        `;
        return;
    }

    let html = '';

    for (const subject of subjects) {
        const subjectExams = exams.filter(e => e.subject_id === subject.id);

        let studentsHtml = '';
        if (subjectExams.length === 0) {
            studentsHtml = `<div style="font-size:0.85rem; color:var(--text-tertiary); margin-top:8px;">Пока никто не сдал</div>`;
        } else {
            studentsHtml = `<div style="display:flex; flex-wrap:wrap; gap:8px; margin-top:12px;">`;
            for (const exam of subjectExams) {
                const url = `/dashboard?type=teacher&exam_id=${exam.id}`;
                const isDone = exam.total_score !== null && exam.total_score !== undefined;
                const score = isDone ? exam.total_score : '—';
                const color = isDone 
                    ? (exam.total_score >= 60 ? 'var(--green-neon)' : 'var(--pink-neon)') 
                    : 'var(--gold-neon)';

                studentsHtml += `
                    <a href="${url}" 
                       style="display:inline-flex; align-items:center; gap:6px; padding:4px 10px; background:rgba(255,255,255,0.05); border:1px solid var(--border-glass); border-radius:20px; text-decoration:none; color:var(--text-primary); font-size:0.85rem; transition:all 0.2s;" 
                       onmouseover="this.style.background='rgba(255,255,255,0.1)'" 
                       onmouseout="this.style.background='rgba(255,255,255,0.05)'">
                        👤 ${exam.student_name || `Студент #${exam.student_id}`}
                        <span style="color:${color}; font-weight:600; font-size:0.75rem;">${score}</span>
                    </a>
                `;
            }
            studentsHtml += `</div>`;
        }

        html += `
            <div class="subject-card" style="flex-direction:column; align-items:stretch;">
                <div class="info" style="margin-bottom:12px;">
                    <div class="name">📚 ${subject.name}</div>
                    <div class="details">
                        📅 ${subject.date || 'Не указана'}
                        <span style="margin:0 8px;">·</span>
                        👨‍🏫 ID преподавателя: ${subject.teacher_id}
                    </div>
                </div>
                <div style="border-top:1px solid var(--border-glass); padding-top:12px;">
                    <div style="font-size:0.85rem; font-weight:600; color:var(--text-secondary); margin-bottom:8px;">📝 Сдавшие экзамен:</div>
                    ${studentsHtml}
                </div>
            </div>
        `;
    }

    container.innerHTML = html;
}

// ================================================================
// СОЗДАНИЕ ПРЕДМЕТА
// ================================================================

window.createSubject = function() {
    const name  = document.getElementById('subjectName').value;
    const desc1 = document.getElementById('desc1').value;
    const desc2 = document.getElementById('desc2').value;
    const desc3 = document.getElementById('desc3').value;
    const file1 = document.getElementById('file1').files[0];
    const file2 = document.getElementById('file2').files[0];
    const file3 = document.getElementById('file3').files[0];

    if (!name || !desc1 || !desc2 || !desc3 || !file1 || !file2 || !file3) {
        showMessage('subjectMessage', '❌ Заполните все поля и загрузите 3 файла', 'error');
        return;
    }

    showMessage('subjectMessage', '⏳ Создание предмета... (это может занять несколько секунд)', 'info');

    const formData = new FormData();
    formData.append('teacher_id', teacherId);
    formData.append('name', name);
    formData.append('description_l_1', desc1);
    formData.append('description_l_2', desc2);
    formData.append('description_l_3', desc3);
    formData.append('files', file1);
    formData.append('files', file2);
    formData.append('files', file3);

    fetch('/api/subjects/create', {
        method: 'POST',
        body: formData
    })
    .then(response => {
        if (!response.ok) {
            return response.json().then(data => { throw new Error(data.detail || 'Ошибка'); });
        }
        return response.json();
    })
    .then(data => {
        showMessage('subjectMessage', `✅ Предмет "${name}" создан (ID: ${data.id})`, 'success');
        document.getElementById('subjectName').value = '';
        document.getElementById('desc1').value = '';
        document.getElementById('desc2').value = '';
        document.getElementById('desc3').value = '';
        document.getElementById('file1').value = '';
        document.getElementById('file2').value = '';
        document.getElementById('file3').value = '';
        loadData();
    })
    .catch(error => {
        showMessage('subjectMessage', `❌ ${error.message}`, 'error');
    });
};

function showMessage(elementId, text, type) {
    const el = document.getElementById(elementId);
    if (!el) return;
    el.textContent = text;
    el.style.color = type === 'success' ? 'var(--green-neon)' :
                     type === 'error'   ? 'var(--pink-neon)'   :
                     type === 'info'    ? 'var(--gold-neon)'   :
                                          'var(--text-secondary)';
}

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