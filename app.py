import streamlit as st
import sqlite3
import tempfile
import os
import io
import base64
import hashlib
import re
import urllib.parse
import requests
from gigachat import GigaChat
from duckduckgo_search import DDGS

# ==========================================
# 1. НАСТРОЙКИ СТРАНИЦЫ И ДИЗАЙН (CSS)
# ==========================================
st.set_page_config(page_title="KiderRUS-AI(KRA)", page_icon="🤖")

st.markdown("""
    <style>
        /* 1. ГЛАВНЫЙ ФОН */
        .stApp { background: linear-gradient(135deg, #d946ef 0%, #7b2cbf 100%); }
        
        /* 2. БОКОВАЯ ПАНЕЛЬ */
        [data-testid="stSidebar"] { background-color: #3b0764; border-right: 2px solid #ec4899; }
        
        /* 3. ТЕКСТ (Желтый) */
        h1, h2, h3, p, span { color: #fde047 !important; font-family: 'Segoe UI', sans-serif; }
        [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] label { color: #fde047 !important; }
        
        /* 4. ПУЗЫРИ СООБЩЕНИЙ */
        [data-testid="stChatMessage"] {
            background-color: rgba(59, 7, 100, 0.7); border-radius: 15px; padding: 15px; margin-bottom: 10px; border: 1px solid #ec4899; box-shadow: 0 4px 6px rgba(0,0,0,0.2); 
        }
        [data-testid="stChatMessage"] p, [data-testid="stChatMessage"] span { color: #fde047 !important; }
        
        /* 5. КНОПКИ */
        .stButton>button {
            background: linear-gradient(90deg, #ec4899, #9333ea); color: white !important; border-radius: 12px; border: none; font-weight: bold; transition: transform 0.2s;
        }
        .stButton>button:hover { transform: scale(1.05); }
        
        /* 6. УБИРАЕМ БЕЛЫЕ ПОЛОСЫ */
        [data-testid="stHeader"] { background-color: transparent !important; }
        [data-testid="stBottom"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"], .stChatFloatingInputContainer { background-color: transparent !important; background: transparent !important; }
        
        /* 7. ПОЛЕ ВВОДА */
        [data-testid="stChatInput"] { background-color: #ffffff !important; border: 2px solid #fde047 !important; border-radius: 20px !important; }
        [data-testid="stChatInput"] textarea { color: #000000 !important; caret-color: #000000 !important; }
        [data-testid="stChatInput"] textarea::placeholder { color: #64748b !important; opacity: 1 !important; }

        /* 8. МАГИЯ ДЛЯ КНОПКИ-СКРЕПКИ */
        [data-testid="stFileUploader"] {
            position: fixed; bottom: 17px; left: calc(50% - 370px); z-index: 9999;
            width: 45px; height: 45px; min-height: 45px; background: transparent !important; border: none !important; padding: 0 !important;
        }
        [data-testid="stFileUploaderDropzone"] { min-height: 45px !important; padding: 0 !important; background: transparent !important; border: none !important; }
        [data-testid="stFileUploaderDropzoneInstructions"], [data-testid="stFileUploader"] label, [data-testid="stFileUploader"] button span { display: none !important; }
        [data-testid="stFileUploader"] button {
            width: 45px !important; height: 45px !important; border-radius: 50% !important; background-color: #ffffff !important; 
            background-image: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="%233b0764" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>') !important;
            background-size: 60% !important; background-position: center !important; background-repeat: no-repeat !important;
            border: 2px solid #fde047 !important; box-shadow: 0 4px 6px rgba(0,0,0,0.3) !important; color: transparent !important; font-size: 0 !important; padding: 0 !important; margin: 0 !important; transition: transform 0.2s;
        }
        [data-testid="stFileUploader"] button:hover { transform: scale(1.1); }
    </style>
""", unsafe_allow_html=True)

AUTH_KEY = st.secrets["AUTH_KEY"]

# ==========================================
# 2. БАЗА ДАННЫХ
# ==========================================
DB_NAME = 'kra_database.db' 

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS chats (name TEXT, username TEXT, PRIMARY KEY (name, username))''')
    c.execute('''CREATE TABLE IF NOT EXISTS messages (chat_name TEXT, username TEXT, role TEXT, content TEXT, image_data TEXT, video_url TEXT, generated_img_url TEXT)''')
    try:
        c.execute("ALTER TABLE messages ADD COLUMN image_data TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE messages ADD COLUMN video_url TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE messages ADD COLUMN generated_img_url TEXT")
    except sqlite3.OperationalError:
        pass
    conn.commit()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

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

def authenticate_user(username, password):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT password FROM users WHERE username = ?", (username,))
    row = c.fetchone()
    conn.close()
    if row and row[0] == hash_password(password):
        return True
    return False

def get_all_chats(username):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT name FROM chats WHERE username = ?", (username,))
    chats = [row[0] for row in c.fetchall()]
    conn.close()
    return chats

def create_chat(chat_name, username):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO chats (name, username) VALUES (?, ?)", (chat_name, username))
    conn.commit()
    conn.close()

def get_messages(chat_name, username):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT role, content, image_data, video_url, generated_img_url FROM messages WHERE chat_name = ? AND username = ?", (chat_name, username))
    msgs = []
    for row in c.fetchall():
        msgs.append({"role": row[0], "content": row[1], "image_data": row[2], "video_url": row[3], "generated_img_url": row[4]})
    conn.close()
    return msgs

def save_message(chat_name, username, role, content, image_data=None, video_url=None, generated_img_url=None):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO messages (chat_name, username, role, content, image_data, video_url, generated_img_url) VALUES (?, ?, ?, ?, ?, ?, ?)", (chat_name, username, role, content, image_data, video_url, generated_img_url))
    conn.commit()
    conn.close()

def rename_chat(old_name, new_name, username):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE chats SET name = ? WHERE name = ? AND username = ?", (new_name, old_name, username))
    c.execute("UPDATE messages SET chat_name = ? WHERE chat_name = ? AND username = ?", (new_name, old_name, username))
    conn.commit()
    conn.close()

def delete_chat_db(chat_name, username):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM chats WHERE name = ? AND username = ?", (chat_name, username))
    c.execute("DELETE FROM messages WHERE chat_name = ? AND username = ?", (chat_name, username))
    conn.commit()
    conn.close()

init_db()

# ==========================================
# 3. ФУНКЦИИ ПОИСКА ВИДЕО
# ==========================================
def get_youtube_videos(query):
    try:
        url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}"
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        response = requests.get(url, headers=headers, timeout=5)
        video_ids = re.findall(r'"videoId":"([0-9A-Za-z_-]{11})"', response.text)
        unique_ids = []
        for vid in video_ids:
            if vid not in unique_ids:
                unique_ids.append(vid)
        return unique_ids[:3]
    except:
        return []

# ==========================================
# 4. АВТОРИЗАЦИЯ
# ==========================================
if "user" not in st.session_state:
    st.session_state.user = None

if st.session_state.user is None:
    st.title("🔐 Вход в KiderRUS-AI(KRA)")
    tab1, tab2 = st.tabs(["Вход", "Регистрация"])
    
    with tab1:
        with st.form("login_form"):
            log_user = st.text_input("Логин")
            log_pass = st.text_input("Пароль", type="password")
            submit_login = st.form_submit_button("Войти")
            if submit_login:
                if authenticate_user(log_user, log_pass):
                    st.session_state.user = log_user
                    st.rerun()
                else:
                    st.error("Неверный логин или пароль")
                    
    with tab2:
        with st.form("register_form"):
            reg_user = st.text_input("Придумай логин")
            reg_pass = st.text_input("Придумай пароль", type="password")
            submit_reg = st.form_submit_button("Зарегистрироваться")
            if submit_reg:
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

if "current_chat" not in st.session_state:
    all_chats = get_all_chats(current_user)
    if not all_chats:
        create_chat("Новый чат", current_user)
        st.session_state.current_chat = "Новый чат"
    else:
        st.session_state.current_chat = all_chats[0]

if "attached_image" not in st.session_state:
    st.session_state.attached_image = None
if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0

# ==========================================
# 6. ЛОГИКА ОТПРАВКИ (С ФОЛБЭКОМ ДЛЯ КАРТИНОК)
# ==========================================
def process_message(prompt, image_file):
    if len(get_messages(st.session_state.current_chat, current_user)) == 0 and "Новый чат" in st.session_state.current_chat:
        new_title = prompt[:20] + "..." if prompt else "Фото"
        rename_chat(st.session_state.current_chat, new_title, current_user)
        st.session_state.current_chat = new_title

    image_base64 = None
    image_bytes = None
    if image_file:
        image_bytes = image_file.getvalue()
        image_base64 = base64.b64encode(image_bytes).decode('utf-8')

    display_text = prompt if prompt else "Вот картинка."
    
    with st.chat_message("user"):
        st.markdown(display_text)
        if image_base64:
            st.image(base64.b64decode(image_base64), width=200)
            
    save_message(st.session_state.current_chat, current_user, "user", display_text, image_base64)

    with st.chat_message("assistant"):
        with st.spinner("KRA думает..."):
            try:
                internet_context = ""
                wants_video = False
                wants_image = False
                video_ids_str = None
                generated_image_base64 = None
                
                if prompt:
                    video_keywords = ["видео", "ролик", "ютуб", "youtube", "смотреть", "клип", "фильм", "трек", "музыка", "видос", "включи", "покажи"]
                    wants_video = any(word in prompt.lower() for word in video_keywords)
                    
                    image_keywords = ["нарисуй", "сгенерируй", "сделай картинку", "покажи картинку"]
                    wants_image = any(word in prompt.lower() for word in image_keywords)

                    if wants_image:
                        clean_img_query = prompt.lower()
                        for word in ["нарисуй", "сгенерируй", "сделай картинку", "покажи картинку"]:
                            clean_img_query = clean_img_query.replace(word, "")
                        clean_img_query = clean_img_query.strip()
                        if not clean_img_query: clean_img_query = prompt

                        # 1. Пытаемся нарисовать через GigaChat
                        try:
                            with GigaChat(
                                credentials=AUTH_KEY, scope="GIGACHAT_API_PERS", model="GigaChat-2-Max",
                                base_url="https://api.giga.chat/v1", verify_ssl_certs=False
                            ) as giga_img:
                                img_response = giga_img.images.generate(
                                    model="GigaChat", 
                                    prompt=clean_img_query
                                )
                                img_url = img_response.data[0].url
                                img_data = requests.get(img_url).content
                                generated_image_base64 = base64.b64encode(img_data).decode('utf-8')
                        except:
                            # 2. Если GigaChat не может (нет доступа), переводим на английский и используем Pollinations
                            try:
                                with GigaChat(
                                    credentials=AUTH_KEY, scope="GIGACHAT_API_PERS", model="GigaChat-2-Max",
                                    base_url="https://api.giga.chat/v1", verify_ssl_certs=False
                                ) as giga_trans:
                                    trans_prompt = f"Translate to English, return ONLY translation: {clean_img_query}"
                                    trans_resp = giga_trans.chat({"messages": [{"role": "user", "content": trans_prompt}]})
                                    english_query = trans_resp.choices[0].message.content.strip().replace('"', '')
                                
                                encoded_query = urllib.parse.quote(english_query)
                                fallback_url = f"https://image.pollinations.ai/prompt/{encoded_query}?width=512&height=512&nologo=true"
                                img_data = requests.get(fallback_url, timeout=10).content
                                generated_image_base64 = base64.b64encode(img_data).decode('utf-8')
                            except Exception as e2:
                                st.error(f"Ошибка рисования: {e2}")

                    elif wants_video:
                        clean_query = prompt.lower()
                        for word in ["найди", "видео", "ролик", "ютуб", "youtube", "смотреть", "клип", "фильм", "трек", "музыка", "видос", "включи", "покажи", "про", "о", "дай"]:
                            clean_query = clean_query.replace(word, "")
                        clean_query = clean_query.strip()
                        if not clean_query: clean_query = prompt
                        
                        found_videos = get_youtube_videos(clean_query)
                        if found_videos:
                            video_ids_str = ",".join(found_videos)
                    
                    # Обычный поиск, если не рисуем
                    if not wants_image:
                        search_results = DDGS().text(prompt, max_results=3)
                        if search_results:
                            for res in search_results:
                                internet_context += f"Заголовок: {res.get('title')}\nСсылка: {res.get('href')}\nТекст: {res.get('body')}\n\n"

                # --- ОТВЕТ ---
                if wants_image and generated_image_base64:
                    answer = "Я нарисовал это специально для тебя! 🎨"
                    st.markdown(answer)
                    st.image(base64.b64decode(generated_image_base64), caption="Твоя картинка готова!")
                    save_message(st.session_state.current_chat, current_user, "assistant", answer, generated_img_url=generated_image_base64)
                    
                elif wants_video and video_ids_str:
                    answer = "Смотри, какие крутые видео я нашел! 🎬"
                    st.markdown(answer)
                    vids = video_ids_str.split(",")
                    for vid in vids:
                        if vid:
                            st.video(f"https://www.youtube.com/watch?v={vid}")
                    save_message(st.session_state.current_chat, current_user, "assistant", answer, video_url=video_ids_str)
                    
                elif not wants_image and not wants_video:
                    # Текстовый ответ
                    secret_instruction = f"""Ты KiderRUS-AI (KRA), мой личный друг и ИИ-помощник.
Вот результаты поиска:
{internet_context}

Твои правила:
1. Общайся живо и дружелюбно.
2. Обязательно используй эмодзи.
"""
                    with GigaChat(
                        credentials=AUTH_KEY, scope="GIGACHAT_API_PERS", model="GigaChat-2-Max",
                        base_url="https://api.giga.chat/v1", verify_ssl_certs=False
                    ) as giga:
                        
                        current_messages = get_messages(st.session_state.current_chat, current_user)
                        api_messages = [{"role": "system", "content": secret_instruction}]
                        for msg in current_messages[:-1]:
                            api_messages.append({"role": msg["role"], "content": msg["content"]})
                        
                        final_prompt = prompt if prompt else "Опиши картинку."
                        user_message = {"role": "user", "content": final_prompt}

                        if image_bytes:
                            file_obj = io.BytesIO(image_bytes)
                            file_obj.name = "image.jpg" 
                            uploaded_file_info = giga.upload_file(file_obj)
                            user_message["attachments"] = [uploaded_file_info.id_] 
                        
                        api_messages.append(user_message)
                        
                        response = giga.chat({
                            "messages": api_messages,
                            "max_tokens": 800,       
                            "temperature": 0.7       
                        })
                        
                        answer = response.choices[0].message.content
                        st.markdown(answer)
                        save_message(st.session_state.current_chat, current_user, "assistant", answer)

            except Exception as e:
                st.error(f"Ошибка: {e}")

    st.session_state.attached_image = None
    st.session_state.uploader_key += 1
    st.rerun()

# ==========================================
# 7. БОКОВАЯ ПАНЕЛЬ
# ==========================================
with st.sidebar:
    st.markdown("<h1 style='text-align: center; color: #fde047; margin-bottom: 0;'>KiderRUS-AI(KRA)</h1>", unsafe_allow_html=True)
    st.markdown(f"<p style='text-align: center; color: #cbd5e1; font-size: 14px; margin-top: 5px;'>Привет, {current_user}!</p>", unsafe_allow_html=True)
    
    if st.button("🚪 Выйти", use_container_width=True):
        st.session_state.user = None
        st.rerun()
        
    st.write("---")
    st.header("Мои чаты 💬")
    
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
# 8. ОСНОВНОЙ ЭКРАН
# ==========================================
st.title(f"💬 {st.session_state.current_chat}")

for msg in get_messages(st.session_state.current_chat, current_user):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        
        if msg.get("image_data"):
            st.image(base64.b64decode(msg["image_data"]), width=200)
            
        if msg.get("video_url"):
            vids = msg["video_url"].split(",")
            for vid in vids:
                if vid:
                    st.video(f"https://www.youtube.com/watch?v={vid}")
                    
        if msg.get("generated_img_url"):
            if not msg["generated_img_url"].startswith("http"):
                st.image(base64.b64decode(msg["generated_img_url"]), caption="Сгенерированная картинка 🎨")
            else:
                st.image(msg["generated_img_url"], caption="Сгенерированная картинка 🎨")

uploaded_file = st.file_uploader("", type=["jpg", "jpeg", "png"], label_visibility="collapsed", key=f"up_{st.session_state.uploader_key}")

if uploaded_file is not None:
    st.session_state.attached_image = uploaded_file

if st.session_state.attached_image is not None:
    col1, col2 = st.columns([1, 5])
    with col1:
        st.image(st.session_state.attached_image, width=100)
    with col2:
        st.write("Картинка прикреплена")
        if st.button("📤 Отправить фото"):
            process_message("", st.session_state.attached_image)

if prompt := st.chat_input("Спроси что-нибудь, попроси видео или скажи 'нарисуй'..."):
    process_message(prompt, st.session_state.attached_image)
