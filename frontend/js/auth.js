/**
 * Модуль авторизации.
 * Управляет входом, регистрацией и состоянием пользователя.
 */

// Ключ, под которым данные пользователя хранятся в localStorage
const USER_STORAGE_KEY = 'neuro_examiner_user';


// ================================================================
// РАБОТА С ХРАНИЛИЩЕМ ПОЛЬЗОВАТЕЛЯ
// ================================================================

/**
 * Получить текущего пользователя из localStorage.
 *
 * @returns {Object|null} Объект пользователя или null, если данных нет / JSON битый.
 */
export function getCurrentUser() {
    try {
        const data = localStorage.getItem(USER_STORAGE_KEY);       // Читаем строку из localStorage
        return data ? JSON.parse(data) : null;                     // Парсим JSON или возвращаем null
    } catch {
        return null;                                               // Если JSON повреждён — null
    }
}

/**
 * Сохранить пользователя в localStorage.
 *
 * @param {Object} userData — объект с данными пользователя.
 */
export function saveUser(userData) {
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(userData));   // Сериализуем и сохраняем
}

/**
 * Удалить пользователя из localStorage (выход).
 */
export function clearUser() {
    localStorage.removeItem(USER_STORAGE_KEY);                     // Удаляем запись по ключу
}


// ================================================================
// ПРОВЕРКА СОСТОЯНИЯ АВТОРИЗАЦИИ
// ================================================================

/**
 * Проверить, авторизован ли пользователь.
 *
 * @returns {boolean} true, если пользователь есть в localStorage.
 */
export function isAuthenticated() {
    return getCurrentUser() !== null;                              // Есть запись — значит авторизован
}

/**
 * Получить роль текущего пользователя.
 *
 * @returns {'teacher'|'student'} Роль пользователя (по умолчанию student).
 */
export function getUserRole() {
    const user = getCurrentUser();                                 // Получаем пользователя
    return user?.is_teacher ? 'teacher' : 'student';               // teacher, если флаг is_teacher=true
}


// ================================================================
// АУТЕНТИФИКАЦИЯ
// ================================================================

/**
 * Вход в систему.
 *
 * @param {string} email — email пользователя.
 * @param {string} password — пароль.
 * @returns {Promise<Object>} { success, user?, message?, redirect? }.
 */
export async function loginUser(email, password) {
    try {
        // Отправляем POST-запрос с email и паролем
        const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },       // Отправляем JSON
            body: JSON.stringify({ email, password })              // Тело запроса
        });

        // Если сервер вернул ошибку — выбрасываем исключение с detail
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка входа');
        }

        const data = await response.json();                        // Разбираем успешный ответ

        // Сохраняем данные пользователя в localStorage
        saveUser({
            id: data.id,
            email: data.email,
            last_name: data.last_name,
            first_name: data.first_name,
            is_teacher: data.is_teacher,
            groupa: data.groupa
        });

        // Возвращаем результат с указанием, куда перенаправлять
        return {
            success: true,
            user: data,
            redirect: data.is_teacher ? '/teacher' : '/student'   // Роль → страница
        };
    } catch (error) {
        // Любая ошибка — единый формат ответа
        return {
            success: false,
            message: error.message || 'Ошибка входа'
        };
    }
}

/**
 * Регистрация пользователя.
 *
 * @param {Object} formData — данные формы регистрации.
 * @returns {Promise<Object>} { success, message, userId? }.
 */
export async function registerUser(formData) {
    try {
        // Отправляем POST-запрос на регистрацию
        const response = await fetch('/api/auth/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                email: formData.email,                             // Email
                password: formData.password,                       // Пароль
                last_name: formData.lastName,                      // Фамилия (camelCase → snake_case)
                first_name: formData.firstName,                    // Имя
                is_teacher: formData.role === 'teacher',           // Роль → флаг преподавателя
                groupa: formData.role === 'student' ? formData.group : null   // Группа только для студентов
            })
        });

        // Обработка ошибки сервера
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Ошибка регистрации');
        }

        const data = await response.json();                        // Разбираем успешный ответ

        // Возвращаем результат без автоматического входа
        return {
            success: true,
            message: 'Регистрация успешна! Теперь вы можете войти.',
            userId: data.id
        };
    } catch (error) {
        // Единый формат ошибки
        return {
            success: false,
            message: error.message || 'Ошибка регистрации'
        };
    }
}


// ================================================================
// ВЫХОД ИЗ СИСТЕМЫ
// ================================================================

/**
 * Выход из системы.
 *
 * Удаляет данные пользователя и перенаправляет на главную страницу.
 */
export function logout() {
    clearUser();                                                   // Очищаем localStorage
    window.location.href = '/';                                    // Редирект на главную
}