/**
 * Логика для дашборда.
 * Загружает отчёты для преподавателя или студента.
 */

import { getCurrentUser } from './auth.js';

let currentUser = null;
let userRole = 'student';

const urlParams  = new URLSearchParams(window.location.search);
const type       = urlParams.get('type');
const examId     = parseInt(urlParams.get('exam_id'));
const subjectId  = parseInt(urlParams.get('subject_id'));
const studentId  = parseInt(urlParams.get('student_id'));

document.addEventListener('DOMContentLoaded', () => {
    const user = getCurrentUser();
    if (!user) { window.location.href = '/'; return; }

    currentUser = user;
    userRole = user.is_teacher ? 'teacher' : 'student';

    document.getElementById('userName').textContent = `${user.is_teacher ? '👨‍🏫' : '👨‍🎓'} ${user.last_name} ${user.first_name}`;
    document.getElementById('userAvatar').textContent = `${user.last_name[0]}${user.first_name[0]}`;
    document.getElementById('roleBadge').textContent = user.is_teacher ? '👨‍🏫 Преподаватель' : '👨‍🎓 Студент';
    document.getElementById('roleBadge').className = `badge-role ${user.is_teacher ? 'teacher' : 'student'}`;

    if (!type && !examId && !subjectId && !studentId) {
        document.getElementById('pageSubtitle').textContent = user.is_teacher ? '📊 Все мои экзамены' : '📊 Мои результаты';
    }

    loadReport();
});

// ================================================================
// ФОРМАТИРОВАНИЕ ОТЧЕТА ДЛЯ СТУДЕНТА
// ================================================================
function formatStudentReport(text) {
    if (!text || text === 'Отчет не найден' || text === 'Экзамен не найден') return 'Отчет не найден';
    if (text.trim().startsWith('{')) {
        try {
            const data = JSON.parse(text);
            if (data.report) return data.report;
            if (data.dialog) return data.dialog;
            let dialog = '';
            if (data.общая_информация) {
                const info = data.общая_информация;
                if (info.дата) dialog += `📅 Дата: ${info.дата}\n`;
                if (info.продолжительность) dialog += `⏱ Продолжительность: ${info.продолжительность}\n`;
                if (info.основной_вопрос) dialog += `📝 Вопрос: ${info.основной_вопрос}\n`;
                dialog += '\n';
            }
            if (data.вопросы) {
                const questions = Array.isArray(data.вопросы) ? data.вопросы : [data.вопросы];
                questions.forEach((q, i) => {
                    dialog += `❓ Вопрос ${i + 1}: ${q.question || q}\n`;
                    if (q.answer) dialog += `💬 Ответ: ${q.answer}\n`;
                    if (q.comment) dialog += `📌 Комментарий: ${q.comment}\n`;
                    if (q.score !== undefined) dialog += `⭐ Оценка: ${q.score}\n`;
                    dialog += '\n';
                });
            }
            if (data.оценка_знаний) {
                const score = data.оценка_знаний;
                if (score.балл !== undefined) dialog += `⭐ Итоговая оценка: ${score.балл}\n`;
                if (score.процент_правильных_ответов !== undefined) dialog += `📊 Процент правильных ответов: ${score.процент_правильных_ответов}%\n`;
                dialog += '\n';
            }
            if (data.рекомендации) {
                const rec = data.рекомендации;
                if (rec.что_повторить) dialog += `💡 Рекомендация: ${rec.что_повторить}\n`;
                if (rec.как_улучшить) dialog += `📖 Как улучшить: ${rec.как_улучшить}\n`;
            }
            if (data.вывод && data.вывод.вердикт) dialog += `\n📌 Вердикт: ${data.вывод.вердикт}\n`;
            return dialog || text;
        } catch (e) { return text; }
    }
    return text;
}

// ================================================================
// ФОРМАТИРОВАНИЕ ОТЧЕТА ДЛЯ ПРЕПОДАВАТЕЛЯ
// ================================================================
function formatTeacherReport(text) {
    if (!text || text === 'Отчет не найден' || text === 'Данный экзамен не существует') return 'Отчет не найден';
    if (text.trim().startsWith('{')) {
        try {
            const data = JSON.parse(text);
            let formatted = '';
            if (data.общая_информация) {
                formatted += '📋 ОБЩАЯ ИНФОРМАЦИЯ\n' + '-'.repeat(40) + '\n';
                const info = data.общая_информация;
                if (info.дата) formatted += `  Дата: ${info.дата}\n`;
                if (info.продолжительность) formatted += `  Продолжительность: ${info.продолжительность}\n`;
                if (info.основной_вопрос) formatted += `  Основной вопрос: ${info.основной_вопрос}\n`;
                if (info.количество_заданных_вопросов !== undefined) formatted += `  Количество вопросов: ${info.количество_заданных_вопросов}\n`;
                formatted += '\n';
            }
            if (data.оценка_знаний) {
                formatted += '📊 ОЦЕНКА ЗНАНИЙ\n' + '-'.repeat(40) + '\n';
                const score = data.оценка_знаний;
                if (score.итоговая_оценка !== undefined) formatted += `  Итоговая оценка: ${score.итоговая_оценка}\n`;
                if (score.процент_правильных_ответов !== undefined) formatted += `  Процент правильных ответов: ${score.процент_правильных_ответов}%\n`;
                if (score.сравнение_с_эталонным_ответом) formatted += `  Сравнение: ${score.сравнение_с_эталонным_ответом}\n`;
                formatted += '\n';
            }
            if (data.сильные_стороны) {
                formatted += '✅ СИЛЬНЫЕ СТОРОНЫ\n' + '-'.repeat(40) + '\n';
                const strong = data.сильные_стороны;
                if (strong.что_студент_знает_хорошо) formatted += `  ${strong.что_студент_знает_хорошо}\n`;
                if (strong.где_показал_глубокое_понимание) formatted += `  ${strong.где_показал_глубокое_понимание}\n`;
                if (strong.примеры_из_диалога) {
                    if (Array.isArray(strong.примеры_из_диалога)) {
                        strong.примеры_из_диалога.forEach(ex => { if (ex) formatted += `    • ${ex}\n`; });
                    } else { formatted += `  ${strong.примеры_из_диалога}\n`; }
                }
                formatted += '\n';
            }
            if (data.слабые_стороны_и_пробелы) {
                formatted += '❌ СЛАБЫЕ СТОРОНЫ\n' + '-'.repeat(40) + '\n';
                const weak = data.слабые_стороны_и_пробелы;
                if (weak.какие_темы_усвоены_плохо) formatted += `  ${weak.какие_темы_усвоены_плохо}\n`;
                if (weak.где_ответы_были_поверхностными_или_неверными) formatted += `  ${weak.где_ответы_были_поверхностными_или_неверными}\n`;
                if (weak.примеры_из_диалога) {
                    if (Array.isArray(weak.примеры_из_диалога)) {
                        weak.примеры_из_диалога.forEach(ex => { if (ex) formatted += `    • ${ex}\n`; });
                    } else { formatted += `  ${weak.примеры_из_диалога}\n`; }
                }
                formatted += '\n';
            }
            if (data.рекомендации) {
                formatted += '💡 РЕКОМЕНДАЦИИ\n' + '-'.repeat(40) + '\n';
                const rec = data.рекомендации;
                if (rec.какие_темы_повторить) formatted += `  Повторить: ${rec.какие_темы_повторить}\n`;
                if (rec.какие_источники_использовать) {
                    if (Array.isArray(rec.какие_источники_использовать)) {
                        rec.какие_источники_использовать.forEach(src => { if (src) formatted += `    • ${src}\n`; });
                    } else { formatted += `  Источники: ${rec.какие_источники_использовать}\n`; }
                }
                if (rec.как_улучшить_понимание_материала) formatted += `  Улучшить: ${rec.как_улучшить_понимание_материала}\n`;
                formatted += '\n';
            }
            if (data.вывод) {
                formatted += '📌 ВЫВОД\n' + '-'.repeat(40) + '\n';
                const conclusion = data.вывод;
                if (conclusion.краткое_резюме_по_студенту) formatted += `  ${conclusion.краткое_резюме_по_студенту}\n`;
                if (conclusion.вердикт) formatted += `  Вердикт: ${conclusion.вердикт}\n`;
                formatted += '\n';
            }
            return formatted || text;
        } catch (e) { return text; }
    }
    return text;
}

// ================================================================
// ЗАГРУЗКА ОТЧЕТА
// ================================================================
async function loadReport() {
    const reportBox = document.getElementById('reportBox');
    const examList  = document.getElementById('examList');

    reportBox.innerHTML = `<div class="loading-text"><div class="spinner"></div><p>Загрузка отчета...</p></div>`;
    examList.style.display = 'none';

    try {
        let reportText = '';
        let info = { date: '—', subject: '—', student: '—' };

        // ============================================================
        // ПРЕПОДАВАТЕЛЬ
        // ============================================================
        if (userRole === 'teacher') {
            const teacherId = currentUser.id;

            if (examId) {
                // Конкретный экзамен
                const response = await fetch(`/api/dashboard/teacher/${teacherId}/${examId}`);
                if (!response.ok) throw new Error('Ошибка загрузки отчета');
                const data = await response.json();
                reportText = data.report || 'Отчет не найден';

                const examRes = await fetch(`/api/exams/${examId}`);
                if (examRes.ok) {
                    const exam = await examRes.json();
                    const subjRes = await fetch(`/api/subjects/${exam.subject_id}`);
                    if (subjRes.ok) { const subj = await subjRes.json(); info.subject = subj.name || 'Неизвестно'; }
                    const studentRes = await fetch(`/api/users/${exam.student_id}`);
                    if (studentRes.ok) {
                        const student = await studentRes.json();
                        info.student = `${student.last_name} ${student.first_name}`;
                        document.getElementById('pageSubtitle').textContent = `📝 Отчет: ${student.last_name} ${student.first_name}`;
                    } else {
                        document.getElementById('pageSubtitle').textContent = `📝 Отчет по экзамену #${examId}`;
                    }
                    info.date = exam.date || '—';
                }
            } else {
                // Все экзамены
                document.getElementById('pageSubtitle').textContent = '📊 Все мои экзамены';
                const examsRes = await fetch(`/api/exams/teacher/${teacherId}`);
                if (!examsRes.ok) throw new Error('Ошибка загрузки экзаменов');
                const exams = await examsRes.json();

                if (exams.length === 0) {
                    reportText = 'У вас пока нет экзаменов.';
                } else {
                    let reports = [];
                    for (const exam of exams) {
                        const resp = await fetch(`/api/dashboard/teacher/${teacherId}/${exam.id}`);
                        if (resp.ok) {
                            const data = await resp.json();
                            if (data.report) reports.push(data.report);
                        }
                    }
                    reportText = reports.join('\n\n' + '='.repeat(80) + '\n\n');
                }
            }

            const formattedReport = formatTeacherReport(reportText);
            if (!formattedReport || formattedReport.trim() === '' || reportText === 'Данный экзамен не существует') {
                reportBox.innerHTML = `<div class="empty"><div class="icon">📋</div><p>Отчет не найден</p></div>`;
            } else {
                reportBox.innerHTML = `<pre>${formattedReport}</pre>`;
            }

        // ============================================================
        // СТУДЕНТ
        // ============================================================
        } else {
            const studentId = currentUser.id;
            const examsRes = await fetch(`/api/exams/student/${studentId}`);
            if (!examsRes.ok) throw new Error('Ошибка загрузки экзаменов');
            const exams = await examsRes.json();

            if (!exams || exams.length === 0) {
                reportBox.innerHTML = `<div class="empty"><div class="icon">📚</div><p>У вас пока нет экзаменов</p><a href="/student" class="btn-primary" style="display:inline-block; width:auto; margin-top:16px; padding:12px 32px; text-decoration:none;">📚 Перейти к предметам</a></div>`;
                return;
            }

            if (examId) {
                const response = await fetch(`/api/dashboard/student/${studentId}/${examId}`);
                if (!response.ok) throw new Error('Ошибка загрузки отчета');
                const data = await response.json();
                reportText = data.report || 'Отчет не найден';

                const examRes = await fetch(`/api/exams/${examId}`);
                if (examRes.ok) {
                    const exam = await examRes.json();
                    const subjRes = await fetch(`/api/subjects/${exam.subject_id}`);
                    if (subjRes.ok) { const subj = await subjRes.json(); info.subject = subj.name || 'Неизвестно'; }
                    info.date = exam.date || '—';
                    info.student = `${currentUser.last_name} ${currentUser.first_name}`;
                }
                document.getElementById('pageSubtitle').textContent = `📝 Отчет по экзамену #${examId}`;

                const formattedReport = formatStudentReport(reportText);
                if (!formattedReport || formattedReport.trim() === '') {
                    reportBox.innerHTML = `<div class="empty"><div class="icon">📋</div><p>Отчет не найден</p></div>`;
                } else {
                    reportBox.innerHTML = `<pre>${formattedReport}</pre>`;
                }
                return;
            }

            // Список экзаменов студента
            examList.style.display = 'block';
            document.getElementById('pageSubtitle').textContent = '📋 Выберите экзамен для просмотра отчета';

            let examsHtml = '';
            let completedCount = 0;
            let totalScore = 0;

            for (const exam of exams) {
                const isCompleted = exam.total_score !== null && exam.total_score !== undefined;
                const subjectName = exam.subject_name || 'Неизвестный предмет';
                if (isCompleted) { completedCount++; totalScore += exam.total_score || 0; }

                const statusText  = isCompleted ? '✅ Завершен' : '⏳ В процессе';
                const statusClass = isCompleted ? 'completed' : 'in-progress';
                const score       = isCompleted ? exam.total_score : '—';
                const scoreClass  = isCompleted ? (exam.total_score >= 73 ? 'good' : exam.total_score >= 60 ? 'medium' : 'bad') : '';

                examsHtml += `
                    <div class="exam-item" onclick="window.location.href='/dashboard?type=student&exam_id=${exam.id}'">
                        <div class="info">
                            <div class="subject">📚 ${subjectName}</div>
                            <div class="details">📅 ${exam.date || 'Дата не указана'}</div>
                        </div>
                        <div style="display:flex; align-items:center; gap:12px;">
                            <span class="status ${statusClass}">${statusText}</span>
                            <span class="score ${scoreClass}">${score}</span>
                            <button class="btn-view">📖 Открыть</button>
                        </div>
                    </div>
                `;
            }

            const avgScore = completedCount > 0 ? Math.round(totalScore / completedCount) : 0;
            examList.innerHTML = `
                <div style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:12px; margin-bottom:16px;">
                    <div style="background:var(--bg-card); border:1px solid var(--border-glass); border-radius:var(--radius-md); padding:12px 16px; text-align:center;">
                        <div style="font-size:1.4rem; font-weight:700; color:var(--green-neon);">${completedCount}</div>
                        <div style="font-size:0.75rem; color:var(--text-secondary);">✅ Завершено</div>
                    </div>
                    <div style="background:var(--bg-card); border:1px solid var(--border-glass); border-radius:var(--radius-md); padding:12px 16px; text-align:center;">
                        <div style="font-size:1.4rem; font-weight:700; color:var(--gold-neon);">${exams.length - completedCount}</div>
                        <div style="font-size:0.75rem; color:var(--text-secondary);">⏳ В процессе</div>
                    </div>
                    <div style="background:var(--bg-card); border:1px solid var(--border-glass); border-radius:var(--radius-md); padding:12px 16px; text-align:center;">
                        <div style="font-size:1.4rem; font-weight:700; color:var(--blue-neon);">${avgScore}</div>
                        <div style="font-size:0.75rem; color:var(--text-secondary);">⭐ Средний балл</div>
                    </div>
                </div>
                <div class="exam-list">${examsHtml}</div>
            `;
            reportBox.innerHTML = `<div class="empty"><div class="icon">👆</div><p>Выберите экзамен из списка выше</p></div>`;
            document.getElementById('infoDate').textContent = '—';
            document.getElementById('infoSubject').textContent = '—';
            document.getElementById('infoStudent').textContent = currentUser ? `${currentUser.last_name} ${currentUser.first_name}` : '—';
        }

        document.getElementById('infoDate').textContent    = info.date    || '—';
        document.getElementById('infoSubject').textContent = info.subject || '—';
        document.getElementById('infoStudent').textContent = info.student || '—';

    } catch (error) {
        console.error('Ошибка:', error);
        reportBox.innerHTML = `<div class="empty" style="color:var(--pink-neon);"><div class="icon">❌</div><p>Ошибка загрузки отчета</p><p style="font-size:0.85rem;">${error.message}</p><button class="btn-refresh" onclick="loadReport()" style="margin-top:12px;">🔄 Попробовать снова</button></div>`;
    }
}

window.loadReport = loadReport;