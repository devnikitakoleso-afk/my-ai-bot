# ==========================================
# ИМПОРТЫ (ПОДКЛЮЧАЕМ БИБЛИОТЕКИ)
# ==========================================
import streamlit as st       # Библиотека для создания сайтов
import sqlite3               # База данных (для хранения чатов)
import tempfile              # Для временных файлов (когда отправляем фото боту)
import os                    # Для работы с файловой системой
import uuid                  # Генератор уникальных ID
import io                    # Для работы с картинками в памяти (не сохраняя на диск)
import base64                # Кодирование картинок в текст (чтобы хранить их в базе)
import hashlib               # Для шифрования паролей (безопасность)
import json                  # Для работы с JSON (нужно для вызова функций рисования)
from gigachat import GigaChat # Наш "мозг" (нейросеть от Сбера)
from duckduckgo_search import DDGS # Поиск в интернете

# ==========================================
# 1. НАСТРОЙКИ СТРАНИЦЫ И ДИЗАЙН (CSS)
# ==========================================
# Задаем название вкладки в браузере и иконку
st.set_page_config(page_title="KiderRUS-AI (KRA)", page_icon="🤖")

# Наш неоновый дизайн (перекрашиваем элементы Streamlit)
st.markdown("""
    <style>
        /* 1. ГЛАВНЫЙ ФОН (Смесь розового и фиолетового) */
        .stApp { background: linear-gradient(135deg, #d946ef 0%, #7b2cbf 100%); }
        
        /* 2. БОКОВАЯ ПАНЕЛЬ (Темно-фиолетовая) */
        [data-testid="stSidebar"] { background-color: #3b0764; border-right: 2px solid #ec4899; }
        
        /* 3. ТЕКСТ (Делаем его желтым и красивым) */
        h1, h2, h3, p, span { color: #fde047 !important; font-family: 'Segoe UI', sans-serif; }
        [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] label { color: #fde047 !important; }
        
        /* 4. ПУЗЫРИ СООБЩЕНИЙ (Полупрозрачные, с розовой рамкой) */
        [data-testid="stChatMessage"] {
            background-color: rgba(59, 7, 100, 0.7); border-radius: 15px; padding: 15px; margin-bottom: 10px; border: 1px solid #ec4899; box-shadow: 0 4px 6px rgba(0,0,0,0.2); 
        }
        [data-testid="stChatMessage"] p, [data-testid="stChatMessage"] span { color: #fde047 !important; }
        
        /* 5. КНОПКИ (Градиент) */
        .stButton>button {
            background: linear-gradient(90deg, #ec4899, #9333ea); color: white !important; border-radius: 12px; border: none; font-weight: bold; transition: transform 0.2s;
        }
        .stButton>button:hover { transform: scale(1.05); }
        
        /* 6. УБИРАЕМ БЕЛЫЕ ПОЛОСЫ (Чтобы сайт был монолитным) */
        [data-testid="stHeader"] { background-color: transparent !important; }
        [data-testid="stBottom"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"], .stChatFloatingInputContainer { background-color: transparent !important; background: transparent !important; }
        
        /* 7. ПОЛЕ ВВОДА (Белое, с желтой рамкой и черным текстом) */
        [data-testid="stChatInput"] { background-color: #ffffff !important; border: 2px solid #fde047 !important; border-radius: 20px !important; }
        [data-testid="stChatInput"] textarea { color: #000000 !important; caret-color: #000000 !important; }
        [data-testid="stChatInput"] textarea::placeholder { color: #64748b !important; opacity: 1 !important; }

        /* 8. МАГИЯ ДЛЯ КНОПКИ-СКРЕПКИ (Приклеиваем к низу) */
        [data-testid="stFileUploader"] {
            position: fixed; bottom: 17px; left: calc(50% - 370px); z-index: 9999;
            width: 45px; height: 45px; min-height: 45px; background: transparent !important; border: none !important; padding: 0 !important;
        }
        [data-testid="stFileUploaderDropzone"] { min-height: 45px !important; padding: 0 !important; background: transparent !important; border: none !important; }
        /* Прячем стандартные надписи */
        [data-testid="stFileUploaderDropzoneInstructions"], [data-testid="stFileUploader"] label, [data-testid="stFileUploader"] button span { display: none !important; }
        /* Рисуем красивую кнопку со скрепкой (SVG-код) */
        [data-testid="stFileUploader"] button {
            width: 45px !important; height: 45px !important; border-radius: 50% !important; background-color: #ffffff !important; 
            background-image: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="%233b0764" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>') !important;
            background-size: 60% !important; background-position: center !important; background-repeat: no-repeat !important;
            border: 2px solid #fde047 !important; box-shadow: 0 4px 6px rgba(0,0,0,0.3) !important; color: transparent !important; font-size: 0 !important; padding: 0 !important; margin: 0 !important; transition: transform 0.2s;
        }
        [data-testid="stFileUploader"] button:hover { transform: scale(1.1); }
    </style>
""", unsafe_allow_html=True)

# Достаем наш секретный ключ из настроек Streamlit (чтобы он не лежал в коде)
AUTH_KEY = st.secrets["AUTH_KEY"]

# ==========================================
# 2. БАЗА ДАННЫХ (SQLite) - ХРАНИМ ВСЁ ЗДЕСЬ
# ==========================================
# Имя файла базы данных
DB_FILE = 'my_chats_v8.db' 

# Функция для создания таблиц (если их еще нет)
def init_db():
    conn = sqlite3.connect(DB_FILE) # Подключаемся
    c = conn.cursor() # Курсор для выполнения команд
    
    # Таблица пользователей (логин и пароль)
    c.execute('''CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT)''')
    # Таблица чатов (какому пользователю принадлежит какой чат)
    c.execute('''CREATE TABLE IF NOT EXISTS chats (username TEXT, name TEXT, PRIMARY KEY (username, name))''')
    # Таблица сообщений (текст и картинка в формате Base64)
    c.execute('''CREATE TABLE IF NOT EXISTS messages (username TEXT, chat_name TEXT, role TEXT, content TEXT, image_data TEXT)''')
    
    conn.commit() # Сохраняем изменения
    conn.close() # Закрываем соединение

# Шифруем пароль (чтобы даже мы не могли его прочитать)
def hash_password(password):
    return hashlib.sha256(password.strip().encode()).hexdigest()

# Создаем нового пользователя
def create_user(username, password):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    try:
        c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username.strip(), hash_password(password)))
        conn.commit()
        return True # Успех
    except sqlite3.IntegrityError:
        return False # Логин уже занят
    finally:
        conn.close()

# Проверяем, правильный ли пароль
def verify_user(username, password):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT password FROM users WHERE username = ?", (username.strip(),))
    result = c.fetchone()
    conn.close()
    if result and result[0] == hash_password(password):
        return True
    return False

# Получаем список всех чатов конкретного пользователя
def get_all_chats(username):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT name FROM chats WHERE username = ?", (username,))
    chats = [row[0] for row in c.fetchall()]
    conn.close()
    return chats

# Создаем новый чат
def create_chat(username, chat_name):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO chats (username, name) VALUES (?, ?)", (username, chat_name))
    conn.commit()
    conn.close()

# Получаем все сообщения из конкретного чата
def get_messages(username, chat_name):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT role, content, image_data FROM messages WHERE username = ? AND chat_name = ?", (username, chat_name))
    # Формируем список словарей для удобства
    msgs = [{"role": row[0], "content": row[1], "image_data": row[2]} for row in c.fetchall()]
    conn.close()
    return msgs

# Сохраняем сообщение (текст и/или картинку)
def save_message(username, chat_name, role, content, image_data=None):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO messages (username, chat_name, role, content, image_data) VALUES (?, ?, ?, ?, ?)", (username, chat_name, role, content, image_data))
    conn.commit()
    conn.close()

# Переименовываем чат
def rename_chat(username, old_name, new_name):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("UPDATE chats SET name = ? WHERE username = ? AND name = ?", (new_name, username, old_name))
    c.execute("UPDATE messages SET chat_name = ? WHERE username = ? AND chat_name = ?", (new_name, username, old_name))
    conn.commit()
    conn.close()

# Удаляем чат
def delete_chat_db(username, chat_name):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM chats WHERE username = ? AND name = ?", (username, chat_name))
    c.execute("DELETE FROM messages WHERE username = ? AND chat_name = ?", (username, chat_name))
    conn.commit()
    conn.close()

# Запускаем создание базы при старте программы
init_db()

# ==========================================
# 3. АВТОРИЗАЦИЯ (ВХОД И РЕГИСТРАЦИЯ)
# ==========================================
# Если пользователь еще не вошел в систему
if "username" not in st.session_state:
    st.title("Добро пожаловать в KiderRUS-AI (KRA) 🤖")
    
    # Создаем две вкладки
    tab1, tab2 = st.tabs(["🔑 Вход", "📝 Регистрация"])
    
    # ВКЛАДКА ВХОДА
    with tab1:
        login_user = st.text_input("Логин", key="login_user")
        login_pass = st.text_input("Пароль", type="password", key="login_pass")
        if st.button("Войти", use_container_width=True):
            if verify_user(login_user, login_pass):
                st.session_state.username = login_user.strip() # Запоминаем пользователя
                st.rerun() # Перезагружаем страницу, чтобы зайти в чат
            else:
                st.error("Неверный логин или пароль!")
                
    # ВКЛАДКА РЕГИСТРАЦИИ
    with tab2:
        reg_user = st.text_input("Придумай логин", key="reg_user")
        reg_pass = st.text_input("Придумай пароль", type="password", key="reg_pass")
        if st.button("Зарегистрироваться", use_container_width=True):
            if len(reg_user.strip()) < 3 or len(reg_pass.strip()) < 3:
                st.warning("Логин и пароль должны быть длиннее 3 символов.")
            elif create_user(reg_user, reg_pass):
                st.success("Аккаунт создан! Теперь перейди на вкладку 'Вход'.")
            else:
                st.error("Этот логин уже занят.")
                
    st.stop() # Останавливаем выполнение кода, пока не войдут

# Если код дошел сюда, значит пользователь успешно вошел
USER = st.session_state.username

# Проверяем, есть ли у него текущий чат
if "current_chat" not in st.session_state:
    all_chats = get_all_chats(USER)
    if not all_chats:
        create_chat(USER, "Новый чат")
        st.session_state.current_chat = "Новый чат"
    else:
        st.session_state.current_chat = all_chats[0]

# Переменные для скрепки (картинки)
if "attached_image" not in st.session_state:
    st.session_state.attached_image = None
if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0


# ==========================================
# 4. САМАЯ ГЛАВНАЯ ФУНКЦИЯ: ОТПРАВКА СООБЩЕНИЯ И РИСОВАНИЕ
# ==========================================
def process_message(prompt, image_file):
    
    # Если чат пустой и называется "Новый чат", переименовываем его в текст вопроса
    if len(get_messages(USER, st.session_state.current_chat)) == 0 and "Новый чат" in st.session_state.current_chat:
        new_title = prompt[:20] + "..." if prompt else "Фото"
        rename_chat(USER, st.session_state.current_chat, new_title)
        st.session_state.current_chat = new_title

    # Готовим картинку к отправке (если пользователь прикрепил файл)
    image_base64 = None
    image_bytes = None
    if image_file:
        image_bytes = image_file.getvalue()
        # Переводим картинку в текст (Base64), чтобы сохранить в базе
        image_base64 = base64.b64encode(image_bytes).decode('utf-8')

    # Показываем сообщение пользователя в чате
    display_text = prompt if prompt else "Вот картинка."
    with st.chat_message("user"):
        st.markdown(display_text)
        if image_base64:
            st.image(base64.b64decode(image_base64), width=200) # Показываем картинку
            
    # Сохраняем в базу
    save_message(USER, st.session_state.current_chat, "user", display_text, image_base64)

    # === ОТВЕТ БОТА ===
    with st.chat_message("assistant"):
        with st.spinner("KRA думает..."):
            try:
                # 1. Ищем в интернете (только если не просят нарисовать)
                internet_context = ""
                if prompt and "нарисуй" not in prompt.lower() and "сгенерируй" not in prompt.lower():
                    search_results = DDGS().text(prompt, max_results=3)
                    if search_results:
                        for res in search_results:
                            internet_context += f"Заголовок: {res.get('title')}\nСсылка: {res.get('href')}\nТекст: {res.get('body')}\n\n"

                # 2. Учим бота его правилам
                secret_instruction = f"""Ты KiderRUS-AI (KRA), мой личный друг и крутой ИИ-помощник.
Вот результаты поиска из интернета:
{internet_context}

Твои правила:
1. Общайся живо, дружелюбно и по делу.
2. Если вопрос сложный, используй списки. Если простой — отвечай 2-3 предложениями.
3. Обязательно используй эмодзи.
4. Обязательно вставляй ссылки из поиска в формате [Название](Ссылка).
5. Если пользователь прислал картинку, подробно опиши, что на ней.
6. Если пользователь просит нарисовать картинку (используй слово "нарисуй" или "сгенерируй"), ОБЯЗАТЕЛЬНО вызови функцию text2image!
"""
                
                # 3. ОПИСЫВАЕМ ИНСТРУМЕНТ РИСОВАНИЯ ДЛЯ НЕЙРОСЕТИ
                # Это как дать художнику кисточку и сказать: "Если попросят - рисуй"
                functions = [
                    {
                        "name": "text2image",
                        "description": "Генерирует изображение по текстовому описанию пользователя",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "query": {
                                    "type": "string",
                                    "description": "Текстовое описание того, что нужно нарисовать (на английском языке)"
                                }
                            },
                            "required": ["query"]
                        }
                    }
                ]
                
                # Подключаемся к нашему "мозгу"
                with GigaChat(
                    credentials=AUTH_KEY, scope="GIGACHAT_API_PERS", model="GigaChat-2-Max", base_url="https://api.giga.chat/v1", verify_ssl_certs=False
                ) as giga:
                    
                    # Берем историю сообщений (чтобы бот помнил контекст)
                    current_messages = get_messages(USER, st.session_state.current_chat)
                    api_messages = [{"role": "system", "content": secret_instruction}]
                    for msg in current_messages[:-1]: # Берем все, кроме последнего (его отправим отдельно)
                        api_messages.append({"role": msg["role"], "content": msg["content"]})
                    
                    # Формируем последнее сообщение от пользователя
                    final_prompt = prompt if prompt else "Опиши эту картинку."
                    user_message = {"role": "user", "content": final_prompt}

                    # Если пользователь прикрепил картинку - загружаем ее в GigaChat
                    if image_bytes:
                        file_obj = io.BytesIO(image_bytes)
                        file_obj.name = "image.jpg" 
                        uploaded_file_info = giga.upload_file(file_obj)
                        user_message["attachments"] = [uploaded_file_info.id_] 
                    
                    api_messages.append(user_message)
                    
                    # ОТПРАВЛЯЕМ ЗАПРОС (с инструментами для рисования!)
                    response = giga.chat({
                        "messages": api_messages, 
                        "max_tokens": 800, 
                        "temperature": 0.7,
                        "functions": functions,       # Передаем список функций
                        "function_call": "auto"       # Разрешаем ИИ самому решить, когда рисовать
                    })
                    
                    message = response.choices[0].message
                    generated_img_base64 = None # Здесь будет наша сгенерированная картинка
                    
                    # --- ПРОВЕРЯЕМ: БОТ РЕШИЛ НАРИСОВАТЬ ИЛИ ПРОСТО ОТВЕТИТЬ? ---
                    # Если он вызвал функцию text2image
                    if message.function_call and message.function_call.name == "text2image":
                        # Вытаскиваем аргументы (там спрятан ID картинки)
                        args = json.loads(message.function_call.arguments)
                        image_uuid = args.get("image_uuid")
                        
                        if image_uuid:
                            # Скачиваем картинку по ID
                            image_file_data = giga.get_image(image_uuid)
                            # Переводим в Base64 (чтобы сохранить в базу и показать)
                            generated_img_base64 = base64.b64encode(image_file_data.content).decode('utf-8')
                            answer = "Вот картинка, которую я нарисовал! 🎨"
                        else:
                            answer = "Я попытался нарисовать, но не смог получить картинку. Попробуй еще раз!"
                    else:
                        # Если он не рисовал, а просто ответил текстом
                        answer = message.content
                    
                    # Показываем ответ на экране
                    st.markdown(answer)
                    if generated_img_base64:
                        st.image(base64.b64decode(generated_img_base64), width=400)
                    
                    # Сохраняем ответ и картинку (если она есть) в базу данных
                    save_message(USER, st.session_state.current_chat, "assistant", answer, generated_img_base64)
                    
            except Exception as e:
                st.error(f"Ошибка: {e}")

    # После отправки очищаем скрепку
    st.session_state.attached_image = None
    st.session_state.uploader_key += 1
    st.rerun()


# ==========================================
# 5. БОКОВАЯ ПАНЕЛЬ (Управление чатами)
# ==========================================
with st.sidebar:
    # Логотип
    st.markdown(f"<h2 style='text-align: center; color: #fde047; margin-bottom: 0;'>🤖 KiderRUS-AI</h2>", unsafe_allow_html=True)
    st.markdown(f"<p style='text-align: center; margin-top: 5px;'>(KRA)<br>Вы вошли как: <b>{USER}</b></p>", unsafe_allow_html=True)
    
    # Кнопка выхода
    if st.button("🚪 Выйти", use_container_width=True):
        del st.session_state.username
        st.rerun()
        
    st.write("---")
    
    # Кнопка создания чата
    if st.button("➕ Создать новый чат", use_container_width=True):
        new_chat_name = f"Новый чат {len(get_all_chats(USER)) + 1}"
        create_chat(USER, new_chat_name)
        st.session_state.current_chat = new_chat_name 
        st.rerun() 

    st.write("---")
    
    # Список чатов
    chat_names = get_all_chats(USER)
    if not chat_names:
        create_chat(USER, "Новый чат")
        chat_names = ["Новый чат"]
        st.session_state.current_chat = "Новый чат"
        
    # Защита от ошибки ValueError (если текущего чата нет в списке)
    if st.session_state.current_chat not in chat_names:
        st.session_state.current_chat = chat_names[0]
        
    selected_chat = st.radio("Выберите чат:", chat_names, index=chat_names.index(st.session_state.current_chat))
    
    if selected_chat != st.session_state.current_chat:
        st.session_state.current_chat = selected_chat
        st.rerun()

    # Блок переименования
    st.write("---")
    st.write("✏️ **Переименовать:**")
    new_name = st.text_input("Новое имя:", value=st.session_state.current_chat, label_visibility="collapsed")
    
    if st.button("Сохранить имя", use_container_width=True):
        if new_name and new_name != st.session_state.current_chat and new_name not in chat_names:
            rename_chat(USER, st.session_state.current_chat, new_name)
            st.session_state.current_chat = new_name
            st.rerun()

    # Блок удаления
    st.write("---")
    if st.button("🗑️ Удалить этот чат", use_container_width=True):
        delete_chat_db(USER, st.session_state.current_chat)
        remaining_chats = get_all_chats(USER)
        if remaining_chats:
            st.session_state.current_chat = remaining_chats[0]
        else:
            create_chat(USER, "Новый чат")
            st.session_state.current_chat = "Новый чат"
        st.rerun()


# ==========================================
# 6. ОСНОВНОЙ ЭКРАН (История сообщений и ввод)
# ==========================================
st.title(f"💬 {st.session_state.current_chat}")

# Показываем историю сообщений из базы
for msg in get_messages(USER, st.session_state.current_chat):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        # Если в сообщении есть картинка (сохраненная в Base64), показываем её
        if msg.get("image_data"):
            st.image(base64.b64decode(msg["image_data"]), width=300)

# Кнопка-скрепка (загрузчик файлов)
uploaded_file = st.file_uploader("", type=["jpg", "jpeg", "png"], label_visibility="collapsed", key=f"up_{st.session_state.uploader_key}")

# Если пользователь выбрал файл, запоминаем его
if uploaded_file is not None:
    st.session_state.attached_image = uploaded_file

# Если картинка прикреплена, показываем её миниатюру и кнопку отправки
if st.session_state.attached_image is not None:
    col1, col2 = st.columns([1, 5])
    with col1:
        st.image(st.session_state.attached_image, width=100)
    with col2:
        st.write("Картинка прикреплена")
        if st.button("📤 Отправить фото"):
            process_message("", st.session_state.attached_image)

# Само поле ввода текста (внизу экрана)
if prompt := st.chat_input("Спроси что-нибудь или попроси нарисовать..."):
    process_message(prompt, st.session_state.attached_image)
