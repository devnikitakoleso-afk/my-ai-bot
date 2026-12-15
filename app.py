# ==========================================
# ИМПОРТ БИБЛИОТЕК (подключаем инструменты)
# ==========================================
import streamlit as st          # Создание сайта
import sqlite3                  # База данных (пользователи, чаты, сообщения)
import tempfile                 # Временные файлы
import os                       # Работа с папками и файлами
import io                       # Потоки данных в памяти
import base64                   # Кодирование картинок в текст для базы
import hashlib                  # Хеширование паролей
import re                       # Регулярные выражения (поиск кода в тексте)
import urllib.parse             # Кодирование ссылок для YouTube
import requests                 # Запросы в интернет
import pypdf                    # Чтение PDF
import docx                     # Чтение Word (.docx)
import uuid                     # Генерация уникальных ID и токенов
import subprocess               # Запуск Python-кода в отдельном процессе
import sys                      # Настройки интерпретатора Python
from gigachat import GigaChat   # Искусственный интеллект KRA
from duckduckgo_search import DDGS  # Поиск в интернете

# ==========================================
# 1. НАСТРОЙКИ СТРАНИЦЫ И ДИЗАЙН (CSS)
# ==========================================
st.set_page_config(page_title="KiderRUS-AI(KRA)", page_icon="🤖")

st.markdown("""
    <style>
        /* 1. ГЛАВНЫЙ ФОН (розово-фиолетовый градиент) */
        .stApp { background: linear-gradient(135deg, #d946ef 0%, #7b2cbf 100%); }
        
        /* 2. БОКОВАЯ ПАНЕЛЬ (темно-фиолетовая с розовой рамкой) */
        [data-testid="stSidebar"] { background-color: #3b0764; border-right: 2px solid #ec4899; }
        
        /* 3. ТЕКСТ (ярко-желтый) */
        h1, h2, h3, p, span { color: #fde047 !important; font-family: 'Segoe UI', sans-serif; }
        [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] label { color: #fde047 !important; }
        
        /* 4. ПУЗЫРИ СООБЩЕНИЙ */
        [data-testid="stChatMessage"] {
            background-color: rgba(59, 7, 100, 0.7); border-radius: 15px; padding: 15px; margin-bottom: 10px; border: 1px solid #ec4899; box-shadow: 0 4px 6px rgba(0,0,0,0.2); 
        }
        [data-testid="stChatMessage"] p, [data-testid="stChatMessage"] span { color: #fde047 !important; }
        
        /* Стили для блоков кода */
        [data-testid="stChatMessage"] pre {
            background-color: #1e1b4b !important;
            border: 1px solid #ec4899 !important;
            border-radius: 10px !important;
        }
        [data-testid="stChatMessage"] pre code { color: #fde047 !important; }
        [data-testid="stChatMessage"] pre span { color: #38bdf8 !important; }
        
        /* 5. КНОПКИ (градиент) */
        .stButton>button {
            background: linear-gradient(90deg, #ec4899, #9333ea); color: white !important; border-radius: 12px; border: none; font-weight: bold; transition: transform 0.2s;
        }
        .stButton>button:hover { transform: scale(1.05); }
        
        /* 6. УБИРАЕМ БЕЛЫЕ ПОЛОСЫ */
        [data-testid="stHeader"] { background-color: transparent !important; }
        [data-testid="stBottom"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"], .stChatFloatingInputContainer { background-color: transparent !important; background: transparent !important; }
        
        /* 7. ПОЛЕ ВВОДА (белое с желтой рамкой) */
        [data-testid="stChatInput"] { background-color: #ffffff !important; border: 2px solid #fde047 !important; border-radius: 20px !important; }
        [data-testid="stChatInput"] textarea { color: #000000 !important; caret-color: #000000 !important; }
        [data-testid="stChatInput"] textarea::placeholder { color: #64748b !important; opacity: 1 !important; }

        /* 8. КНОПКА-СКРЕПКА ВНИЗУ */
        [data-testid="stFileUploader"] {
            position: fixed; bottom: 17px; left: calc(50% - 370px); z-index: 9999;
            width: 45px; height: 45px; min-height: 45px; background: transparent !important; border: none !important; padding: 0 !important;
        }
        [data-testid="stFileUploaderDropzone"] { min-height: 45px !important; padding: 0 !important; background: transparent !important; border: none !important; }
        [data-testid="stFileUploaderDropzoneInstructions"], 
        [data-testid="stFileUploader"] label, 
        [data-testid="stFileUploader"] button span { display: none !important; }
        [data-testid="stFileUploader"] button {
            width: 45px !important; height: 45px !important; border-radius: 50% !important; background-color: #ffffff !important; 
            background-image: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="%233b0764" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>') !important;
            background-size: 60% !important; background-position: center !important; background-repeat: no-repeat !important;
            border: 2px solid #fde047 !important; box-shadow: 0 4px 6px rgba(0,0,0,0.3) !important; color: transparent !important; font-size: 0 !important; padding: 0 !important; margin: 0 !important; transition: transform 0.2s;
        }
        [data-testid="stFileUploader"] button:hover { transform: scale(1.1); }
    </style>
""", unsafe_allow_html=True)

# Секретный ключ от GigaChat из настроек Streamlit Cloud
AUTH_KEY = st.secrets["AUTH_KEY"]

# ==========================================
# 2. БАЗА ДАННЫХ (SQLite)
# ==========================================
DB_NAME = 'kra_database.db'

# Создаём таблицы при запуске и добавляем новые колонки, если база старая
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT, session_token TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS chats (name TEXT, username TEXT, PRIMARY KEY (name, username))''')
    c.execute('''CREATE TABLE IF NOT EXISTS messages (chat_name TEXT, username TEXT, role TEXT, content TEXT, image_data TEXT, video_url TEXT, generated_img_url TEXT)''')
    try: c.execute("ALTER TABLE users ADD COLUMN session_token TEXT")
    except: pass
    try: c.execute("ALTER TABLE messages ADD COLUMN image_data TEXT")
    except: pass
    try: c.execute("ALTER TABLE messages ADD COLUMN video_url TEXT")
    except: pass
    try: c.execute("ALTER TABLE messages ADD COLUMN generated_img_url TEXT")
    except: pass
    conn.commit()
    conn.close()

# Превращаем пароль в необратимый хеш SHA-256
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# Регистрация нового пользователя
def register_user(username, password):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, hash_password(password)))
        conn.commit()
        success = True
    except sqlite3.IntegrityError:
        success = False
    conn.close()
    return success

# Проверка логина и пароля
def authenticate_user(username, password):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT password FROM users WHERE username = ?", (username,))
    row = c.fetchone()
    conn.close()
    return row and row[0] == hash_password(password)

# Создаём токен сессии, чтобы не вводить пароль после F5
def create_session_token(username):
    token = str(uuid.uuid4())
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE users SET session_token = ? WHERE username = ?", (token, username))
    conn.commit()
    conn.close()
    return token

# Ищем пользователя по токену из ссылки
def get_user_by_token(token):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT username FROM users WHERE session_token = ?", (token,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None

# Получаем список чатов пользователя
def get_all_chats(username):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT name FROM chats WHERE username = ?", (username,))
    chats = [row[0] for row in c.fetchall()]
    conn.close()
    return chats

# Создаём новый чат
def create_chat(chat_name, username):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO chats (name, username) VALUES (?, ?)", (chat_name, username))
    conn.commit()
    conn.close()

# Достаём все сообщения из чата
def get_messages(chat_name, username):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT role, content, image_data, video_url, generated_img_url FROM messages WHERE chat_name = ? AND username = ?", (chat_name, username))
    msgs = [{"role": r[0], "content": r[1], "image_data": r[2], "video_url": r[3], "generated_img_url": r[4]} for r in c.fetchall()]
    conn.close()
    return msgs

# Сохраняем сообщение в базу
def save_message(chat_name, username, role, content, image_data=None, video_url=None, generated_img_url=None):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO messages (chat_name, username, role, content, image_data, video_url, generated_img_url) VALUES (?, ?, ?, ?, ?, ?, ?)", (chat_name, username, role, content, image_data, video_url, generated_img_url))
    conn.commit()
    conn.close()

# Переименовываем чат
def rename_chat(old_name, new_name, username):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE chats SET name = ? WHERE name = ? AND username = ?", (new_name, old_name, username))
    c.execute("UPDATE messages SET chat_name = ? WHERE chat_name = ? AND username = ?", (new_name, old_name, username))
    conn.commit()
    conn.close()

# Удаляем чат и все его сообщения
def delete_chat_db(chat_name, username):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM chats WHERE name = ? AND username = ?", (chat_name, username))
    c.execute("DELETE FROM messages WHERE chat_name = ? AND username = ?", (chat_name, username))
    conn.commit()
    conn.close()

# Запускаем базу при старте
init_db()

# ==========================================
# 3. ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ==========================================
# Поиск видео на YouTube
def get_youtube_videos(query):
    try:
        url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}"
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers, timeout=5)
        video_ids = re.findall(r'"videoId":"([0-9A-Za-z_-]{11})"', response.text)
        unique_ids = []
        for vid in video_ids:
            if vid not in unique_ids: unique_ids.append(vid)
        return unique_ids[:3]
    except: return []

# Извлечение текста из PDF, Word или TXT
def extract_text_from_file(uploaded_file):
    text = ""
    try:
        if uploaded_file.name.endswith('.pdf'):
            pdf_reader = pypdf.PdfReader(uploaded_file)
            for page in pdf_reader.pages:
                text += (page.extract_text() or "") + "\n"
        elif uploaded_file.name.endswith('.docx'):
            doc = docx.Document(uploaded_file)
            for para in doc.paragraphs:
                text += para.text + "\n"
        elif uploaded_file.name.endswith('.txt'):
            text = uploaded_file.getvalue().decode('utf-8')
    except Exception as e:
        st.error(f"Ошибка при чтении файла: {e}")
    return text

# Красиво выводим ответ ИИ: текст + блоки кода
def render_assistant_content(text):
    pattern = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL)
    matches = list(pattern.finditer(text))
    if not matches:
        st.markdown(text)
        return []
    last_pos = 0
    extracted_codes = []
    for m in matches:
        before = text[last_pos:m.start()].strip()
        if before:
            st.markdown(before)
        code = m.group(1).strip()
        if code:
            extracted_codes.append(code)
            st.code(code, language="python")
        last_pos = m.end()
    after = text[last_pos:].strip()
    if after:
        st.markdown(after)
    return extracted_codes

# Запуск Python-кода (с защитой от графики и серверов, лимит 2 минуты)
def run_python_code(code_str):
    # 1. Проверяем, не создаёт ли код графическое окно (Tkinter, Pygame и т.д.)
    gui_keywords = ["tkinter", "Tk(", "mainloop(", "pygame", "turtle", "PyQt", "PySide", "wx.", "cv2.imshow", "matplotlib.pyplot.show"]
    if any(word in code_str for word in gui_keywords):
        return None, "🖥️ Этот код создаёт графическое окно (Tkinter/Pygame/черепашка). На сервере Streamlit нет монитора и библиотеки окон, поэтому запустить окно прямо на сайте нельзя. Скопируй этот код в VS Code и запусти там — на твоём компьютере всё откроется! 😎"

    # 2. Проверяем, не запускает ли код свой веб-сервер
    server_keywords = ["HTTPServer", "serve_forever", "socket.bind", "flask", "uvicorn", "app.run("]
    if any(word in code_str for word in server_keywords):
        return None, "🌐 Этот код запускает свой веб-сервер. На сайте Streamlit порт уже занят самим сайтом! Скопируй код в VS Code и запусти локально."

    # 3. Проверяем наличие input()
    has_input = "input(" in code_str
    try:
        # Автоматические ответы, если код просит ввод
        test_inputs = "1\n2\n3\n4\n5\n6\n7\n8\n9\n10\nда\nнет\nтест\n"
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"

        # Запускаем код в отдельном процессе с лимитом 120 секунд
        process = subprocess.run(
            [sys.executable, "-c", code_str],
            input=test_inputs,
            text=True,
            capture_output=True,
            timeout=120,
            env=env
        )

        err_text = process.stderr or ""
        out_text = process.stdout or ""

        # Если программа пыталась читать ввод, а тестовые ответы кончились
        if "EOFError" in err_text or ("_tkinter" in err_text):
            return out_text, "⚠️ Это интерактивная программа или окно Tkinter. На сайте нет консоли/монитора для ручного ввода — скопируй код в VS Code и запусти там!\n\nЧто успела вывести программа:\n" + out_text

        if has_input and not err_text:
            out_text += "\n\n(Примечание: ответы на input() подставлены автоматически: 1, 2, 3...)"

        return out_text, err_text
    except subprocess.TimeoutExpired:
        return None, "⏰ Превышено время ожидания (2 минуты). Скорее всего, в коде бесконечный цикл while True или он очень долго ждёт ввода. Проверь циклы!"
    except Exception as e:
        return None, f"Ошибка запуска: {e}"

# ==========================================
# 4. АВТОРИЗАЦИЯ (С ЗАПОМИНАНИЕМ ВХОДА)
# ==========================================
if "user" not in st.session_state: st.session_state.user = None

# Восстановление входа по токену из адресной строки
if st.session_state.user is None:
    saved_token = st.query_params.get("token")
    if saved_token:
        found_user = get_user_by_token(saved_token)
        if found_user:
            st.session_state.user = found_user

# Экран входа и регистрации
if st.session_state.user is None:
    st.title("🔐 Вход в KiderRUS-AI(KRA)")
    tab1, tab2 = st.tabs(["Вход", "Регистрация"])

    with tab1:
        with st.form("login_form"):
            log_user = st.text_input("Логин")
            log_pass = st.text_input("Пароль", type="password")
            if st.form_submit_button("Войти"):
                if authenticate_user(log_user, log_pass):
                    st.session_state.user = log_user
                    token = create_session_token(log_user)
                    st.query_params["token"] = token
                    st.rerun()
                else: st.error("Неверный логин или пароль")

    with tab2:
        with st.form("register_form"):
            reg_user = st.text_input("Придумай логин")
            reg_pass = st.text_input("Придумай пароль", type="password")
            if st.form_submit_button("Зарегистрироваться"):
                if len(reg_user) < 3 or len(reg_pass) < 4:
                    st.warning("Логин от 3 символов, пароль от 4.")
                elif register_user(reg_user, reg_pass):
                    st.success("Аккаунт создан! Войдите во вкладке 'Вход'.")
                else:
                    st.error("Этот логин уже занят.")
    st.stop()

# ==========================================
# 5. ИНИЦИАЛИЗАЦИЯ
# ==========================================
current_user = st.session_state.user

# Выбираем первый чат, если текущий ещё не задан
if "current_chat" not in st.session_state:
    all_chats = get_all_chats(current_user)
    if not all_chats:
        create_chat("Новый чат", current_user)
        st.session_state.current_chat = "Новый чат"
    else:
        st.session_state.current_chat = all_chats[0]

if "attached_file" not in st.session_state: st.session_state.attached_file = None
if "uploader_key" not in st.session_state: st.session_state.uploader_key = 0

# ==========================================
# 6. ЛОГИКА ОТПРАВКИ СООБЩЕНИЯ
# ==========================================
def process_message(prompt, file):
    # Переименовываем новый чат по первому сообщению
    if len(get_messages(st.session_state.current_chat, current_user)) == 0 and "Новый чат" in st.session_state.current_chat:
        new_title = prompt[:20] + "..." if prompt else "Файл"
        rename_chat(st.session_state.current_chat, new_title, current_user)
        st.session_state.current_chat = new_title

    image_base64 = None
    image_bytes = None
    document_text = ""

    # Обработка прикреплённого файла
    if file:
        if file.name.lower().endswith(('.jpg', '.jpeg', '.png')):
            image_bytes = file.getvalue()
            image_base64 = base64.b64encode(image_bytes).decode('utf-8')
        else:
            document_text = extract_text_from_file(file)

    # Отображаем сообщение пользователя
    display_text = prompt if prompt else "Вот файл."
    with st.chat_message("user"):
        st.markdown(display_text)
        if image_base64: st.image(base64.b64decode(image_base64), width=200)
        if document_text: st.info(f"📄 Прикреплен документ: {file.name}")

    save_message(st.session_state.current_chat, current_user, "user", display_text, image_base64)

    # Ответ ассистента
    with st.chat_message("assistant"):
        with st.spinner("KRA думает..."):
            try:
                internet_context = ""
                wants_video = False
                wants_image = False
                wants_code = False
                video_ids_str = None
                generated_image_base64 = None

                if prompt:
                    video_keywords = ["видео", "ролик", "ютуб", "youtube", "смотреть", "клип", "фильм", "трек", "музыка", "видос", "включи", "покажи"]
                    wants_video = any(word in prompt.lower() for word in video_keywords)

                    image_keywords = ["нарисуй", "сгенерируй", "сделай картинку", "покажи картинку"]
                    wants_image = any(word in prompt.lower() for word in image_keywords)

                    code_keywords = ["python", "питон", "код", "программ", "скрипт", "функци", "калькулятор", "игру на", "напиши игру", "напиши код", "как написать"]
                    wants_code = any(word in prompt.lower() for word in code_keywords)

                    search_results = DDGS().text(prompt, max_results=3)
                    if search_results:
                        for res in search_results:
                            internet_context += f"Заголовок: {res.get('title')}\nСсылка: {res.get('href')}\nТекст: {res.get('body')}\n\n"

                if wants_code:
                    # Умная инструкция для Код-Мастера
                    secret_instruction = f"""Ты KiderRUS-AI (KRA) в режиме Код-Мастер.
Пользователь учится в 7 классе и изучает Python. 
Напиши чистый, понятный код на Python. Обязательно оберни весь код в блок ```python ... ```.
Внутри кода пиши понятные русские комментарии.
ВАЖНО: не используй tkinter, pygame, turtle, flask и веб-серверы для запуска на сайте — сайт работает на сервере без монитора!
Пиши код, который сразу выводит результат через print() (калькулятор на функциях, генератор паролей, решение задачи и т.д.).
Если нужен ввод, делай его простым или избегай бесконечных циклов.
После блока кода объясни, как он работает.
Вот результаты поиска, если нужны:
{internet_context}
"""
                else:
                    secret_instruction = f"""Ты KiderRUS-AI (KRA), мой личный друг и ИИ-помощник.
Вот результаты поиска из интернета:
{internet_context}

А ВОТ ТЕКСТ ДОКУМЕНТА, КОТОРЫЙ ПРИСЛАЛ ПОЛЬЗОВАТЕЛЬ:
{document_text}

Твои правила:
1. Общайся живо и дружелюбно.
2. Обязательно используй эмодзи.
3. Если есть текст документа, используй его для ответа.
"""

                # Запрос к GigaChat
                with GigaChat(
                    credentials=AUTH_KEY, scope="GIGACHAT_API_PERS", model="GigaChat-2-Max",
                    base_url="https://api.giga.chat/v1", verify_ssl_certs=False
                ) as giga:
                    current_messages = get_messages(st.session_state.current_chat, current_user)
                    api_messages = [{"role": "system", "content": secret_instruction}]
                    for msg in current_messages[:-1]:
                        api_messages.append({"role": msg["role"], "content": msg["content"]})

                    user_message = {"role": "user", "content": prompt}
                    if image_bytes:
                        file_obj = io.BytesIO(image_bytes)
                        file_obj.name = "image.jpg"
                        uploaded_file_info = giga.upload_file(file_obj)
                        user_message["attachments"] = [uploaded_file_info.id_]

                    api_messages.append(user_message)
                    response = giga.chat({"messages": api_messages, "max_tokens": 1500, "temperature": 0.7})
                    answer = response.choices[0].message.content

                    # Выводим ответ и ловим блоки кода
                    codes_in_answer = render_assistant_content(answer)

                    # Кнопка запуска для каждого блока кода
                    for code_idx, code_text in enumerate(codes_in_answer):
                        if st.button("▶️ Запустить код прямо здесь", key=f"live_run_{uuid.uuid4()}_{code_idx}"):
                            out, err = run_python_code(code_text)
                            if out:
                                st.success("Результат работы программы:")
                                st.code(out, language="text")
                            if err:
                                st.error(f"Ошибки/предупреждения:\n{err}")

                # Генерация картинки
                if wants_image:
                    clean_img_query = prompt.lower()
                    for word in ["нарисуй", "сгенерируй", "сделай картинку", "покажи картинку"]:
                        clean_img_query = clean_img_query.replace(word, "")
                    clean_img_query = clean_img_query.strip() or prompt

                    try:
                        with GigaChat(credentials=AUTH_KEY, scope="GIGACHAT_API_PERS", model="GigaChat-2-Max", base_url="https://api.giga.chat/v1", verify_ssl_certs=False) as giga_img:
                            img_response = giga_img.images.generate(model="GigaChat", prompt=clean_img_query)
                            img_data = requests.get(img_response.data[0].url).content
                            generated_image_base64 = base64.b64encode(img_data).decode('utf-8')
                    except:
                        try:
                            with GigaChat(credentials=AUTH_KEY, scope="GIGACHAT_API_PERS", model="GigaChat-2-Max", base_url="https://api.giga.chat/v1", verify_ssl_certs=False) as giga_trans:
                                trans_resp = giga_trans.chat({"messages": [{"role": "user", "content": f"Translate to English, return ONLY translation: {clean_img_query}"}]})
                                english_query = trans_resp.choices[0].message.content.strip().replace('"', '')
                            fallback_url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(english_query)}?width=512&height=512&nologo=true"
                            img_data = requests.get(fallback_url, timeout=10).content
                            generated_image_base64 = base64.b64encode(img_data).decode('utf-8')
                        except Exception as e: st.error(f"Ошибка рисования: {e}")

                    if generated_image_base64:
                        st.image(base64.b64decode(generated_image_base64), caption="Твоя картинка готова!")

                # Поиск видео
                elif wants_video:
                    clean_query = prompt.lower()
                    for word in ["найди", "видео", "ролик", "ютуб", "youtube", "смотреть", "клип", "фильм", "трек", "музыка", "видос", "включи", "покажи", "про", "о", "дай"]:
                        clean_query = clean_query.replace(word, "")
                    clean_query = clean_query.strip() or prompt

                    found_videos = get_youtube_videos(clean_query)
                    if found_videos:
                        video_ids_str = ",".join(found_videos)
                        for vid in video_ids_str.split(","):
                            if vid: st.video(f"https://www.youtube.com/watch?v={vid}")

                save_message(st.session_state.current_chat, current_user, "assistant", answer, video_url=video_ids_str, generated_img_url=generated_image_base64)

            except Exception as e:
                st.error(f"Критическая ошибка: {e}")

    # Сбрасываем файл и перезапускаем страницу
    st.session_state.attached_file = None
    st.session_state.uploader_key += 1
    st.rerun()

# ==========================================
# 7. БОКОВАЯ ПАНЕЛЬ
# ==========================================
with st.sidebar:
    st.markdown("<h1 style='text-align: center; color: #fde047; margin-bottom: 0;'>KiderRUS-AI(KRA)</h1>", unsafe_allow_html=True)
    st.markdown(f"<p style='text-align: center; color: #cbd5e1; font-size: 14px; margin-top: 5px;'>Привет, {current_user}!</p>", unsafe_allow_html=True)

    # Выход из аккаунта
    if st.button("🚪 Выйти", use_container_width=True):
        if st.session_state.user:
            conn = sqlite3.connect(DB_NAME)
            c = conn.cursor()
            c.execute("UPDATE users SET session_token = NULL WHERE username = ?", (st.session_state.user,))
            conn.commit()
            conn.close()
        st.session_state.user = None
        st.query_params.clear()
        st.rerun()

    st.write("---")
    st.header("Мои чаты 💬")

    # Новый чат
    if st.button("➕ Создать новый чат", use_container_width=True):
        new_chat_name = f"Новый чат {len(get_all_chats(current_user)) + 1}"
        create_chat(new_chat_name, current_user)
        st.session_state.current_chat = new_chat_name
        st.rerun()

    st.write("---")

    chat_names = get_all_chats(current_user)
    if not chat_names:
        create_chat("Новый чат", current_user)
        chat_names = ["Новый чат"]
        st.session_state.current_chat = "Новый чат"

    selected_chat = st.radio("Выберите чат:", chat_names, index=chat_names.index(st.session_state.current_chat))

    if selected_chat != st.session_state.current_chat:
        st.session_state.current_chat = selected_chat
        st.rerun()

    st.write("---")
    st.write("✏️ **Переименовать:**")
    new_name = st.text_input("Новое имя:", value=st.session_state.current_chat, label_visibility="collapsed")

    if st.button("Сохранить имя", use_container_width=True):
        if new_name and new_name != st.session_state.current_chat and new_name not in chat_names:
            rename_chat(st.session_state.current_chat, new_name, current_user)
            st.session_state.current_chat = new_name
            st.rerun()

    st.write("---")
    if st.button("🗑️ Удалить этот чат", use_container_width=True):
        delete_chat_db(st.session_state.current_chat, current_user)
        remaining_chats = get_all_chats(current_user)
        if remaining_chats:
            st.session_state.current_chat = remaining_chats[0]
        else:
            create_chat("Новый чат", current_user)
            st.session_state.current_chat = "Новый чат"
        st.rerun()

# ==========================================
# 8. ОСНОВНОЙ ЭКРАН (ЧАТ)
# ==========================================
st.title(f"💬 {st.session_state.current_chat}")

# История сообщений
for msg_idx, msg in enumerate(get_messages(st.session_state.current_chat, current_user)):
    with st.chat_message(msg["role"]):
        if msg["role"] == "assistant":
            extracted_codes = render_assistant_content(msg["content"])
            for code_idx, code_text in enumerate(extracted_codes):
                if st.button("▶️ Запустить код", key=f"hist_run_{st.session_state.current_chat}_{msg_idx}_{code_idx}"):
                    out, err = run_python_code(code_text)
                    if out:
                        st.success("Результат работы программы:")
                        st.code(out, language="text")
                    if err:
                        st.error(f"Ошибки/предупреждения:\n{err}")
        else:
            st.markdown(msg["content"])

        if msg.get("image_data"):
            st.image(base64.b64decode(msg["image_data"]), width=200)
        if msg.get("video_url"):
            for vid in msg["video_url"].split(","):
                if vid: st.video(f"https://www.youtube.com/watch?v={vid}")
        if msg.get("generated_img_url"):
            if not msg["generated_img_url"].startswith("http"):
                st.image(base64.b64decode(msg["generated_img_url"]), caption="Сгенерированная картинка 🎨")
            else:
                st.image(msg["generated_img_url"], caption="Сгенерированная картинка 🎨")

# Скрепка для загрузки файлов
uploaded_file = st.file_uploader(
    "",
    type=None,
    label_visibility="collapsed",
    key=f"up_{st.session_state.uploader_key}"
)

if uploaded_file is not None:
    allowed_extensions = ('.jpg', '.jpeg', '.png', '.pdf', '.docx', '.txt')
    if uploaded_file.name.lower().endswith(allowed_extensions):
        st.session_state.attached_file = uploaded_file
    else:
        st.error("❌ Этот формат не поддерживается. Загрузи картинку, PDF, Word или TXT.")
        st.session_state.attached_file = None

if st.session_state.attached_file is not None:
    file = st.session_state.attached_file
    if file.name.lower().endswith(('.jpg', '.jpeg', '.png')):
        st.image(file, width=100)
        st.caption("Прикреплена картинка")
    else:
        st.info(f"📄 Прикреплен документ: {file.name}")

    if st.button("📤 Отправить только файл"):
        default_prompt = "Опиши эту картинку." if file.name.lower().endswith(('.jpg', '.jpeg', '.png')) else "Сделай краткий конспект или анализ этого документа."
        process_message(default_prompt, st.session_state.attached_file)

# Поле ввода
if prompt := st.chat_input("Спроси что-нибудь, попроси код или прикрепи файл..."):
    process_message(prompt, st.session_state.attached_file)
