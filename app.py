import streamlit as st
import sqlite3
import tempfile
import os
from gigachat import GigaChat
from duckduckgo_search import DDGS

# ==========================================
# 1. НАСТРОЙКИ СТРАНИЦЫ И ДИЗАЙН (CSS)
# ==========================================
st.set_page_config(page_title="Мой ИИ-Ассистент", page_icon="🤖")

st.markdown("""
    <style>
        /* 1. ГЛАВНЫЙ ФОН */
        .stApp {
            background: linear-gradient(135deg, #d946ef 0%, #7b2cbf 100%);
        }
        
        /* 2. БОКОВАЯ ПАНЕЛЬ */
        [data-testid="stSidebar"] {
            background-color: #3b0764; 
            border-right: 2px solid #ec4899;
        }
        
        /* 3. ТЕКСТ (Желтый) */
        h1, h2, h3, p, span {
            color: #fde047 !important; 
            font-family: 'Segoe UI', sans-serif;
        }
        
        [data-testid="stSidebar"] h1, 
        [data-testid="stSidebar"] h2, 
        [data-testid="stSidebar"] p, 
        [data-testid="stSidebar"] span, 
        [data-testid="stSidebar"] label {
            color: #fde047 !important;
        }
        
        /* 4. ПУЗЫРИ СООБЩЕНИЙ */
        [data-testid="stChatMessage"] {
            background-color: rgba(59, 7, 100, 0.7); 
            border-radius: 15px;
            padding: 15px;
            margin-bottom: 10px;
            border: 1px solid #ec4899;
            box-shadow: 0 4px 6px rgba(0,0,0,0.2); 
        }
        
        [data-testid="stChatMessage"] p, 
        [data-testid="stChatMessage"] span {
            color: #fde047 !important; 
        }
        
        /* 5. КНОПКИ */
        .stButton>button {
            background: linear-gradient(90deg, #ec4899, #9333ea);
            color: white !important;
            border-radius: 12px;
            border: none;
            font-weight: bold;
            transition: transform 0.2s;
        }
        .stButton>button:hover {
            transform: scale(1.05);
        }
        
        /* 6. УБИРАЕМ БЕЛЫЕ ПОЛОСЫ */
        [data-testid="stHeader"] {
            background-color: transparent !important;
        }
        [data-testid="stBottom"], 
        [data-testid="stBottom"] > div,
        [data-testid="stBottomBlockContainer"],
        .stChatFloatingInputContainer {
            background-color: transparent !important;
            background: transparent !important;
        }
        
        /* 7. ПОЛЕ ВВОДА */
        [data-testid="stChatInput"] {
            background-color: #ffffff !important;
            border: 2px solid #fde047 !important; 
            border-radius: 20px !important;
        }

        [data-testid="stChatInput"] textarea {
            color: #000000 !important;
            caret-color: #000000 !important;
        }
        
        [data-testid="stChatInput"] textarea::placeholder {
            color: #64748b !important; 
            opacity: 1 !important;
        }

        /* ==========================================
           8. МАГИЯ ДЛЯ КНОПКИ-СКРЕПКИ
           ========================================== */
        /* Приклеиваем загрузчик к низу экрана, слева от поля ввода */
        [data-testid="stFileUploader"] {
            position: fixed;
            bottom: 17px; 
            left: calc(50% - 370px); 
            z-index: 9999;
            width: 45px;
            height: 45px;
            min-height: 45px;
            background: transparent !important;
            border: none !important;
            padding: 0 !important;
        }
        
        /* Прячем стандартную зону загрузки */
        [data-testid="stFileUploaderDropzone"] {
            min-height: 45px !important;
            padding: 0 !important;
            background: transparent !important;
            border: none !important;
        }
        
        /* Прячем текст и инструкции */
        [data-testid="stFileUploaderDropzoneInstructions"],
        [data-testid="stFileUploader"] label,
        [data-testid="stFileUploader"] button span {
            display: none !important;
        }
        
        /* Сама кнопка: белая, круглая, со скрепкой */
        [data-testid="stFileUploader"] button {
            width: 45px !important;
            height: 45px !important;
            border-radius: 50% !important;
            background-color: #ffffff !important; 
            
            /* Вставляем чистую SVG-иконку скрепки */
            background-image: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="%233b0764" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>') !important;
            background-size: 60% !important;
            background-position: center !important;
            background-repeat: no-repeat !important;
            
            border: 2px solid #fde047 !important; 
            box-shadow: 0 4px 6px rgba(0,0,0,0.3) !important;
            
            color: transparent !important;
            font-size: 0 !important;
            padding: 0 !important;
            margin: 0 !important;
            transition: transform 0.2s;
        }
        
        [data-testid="stFileUploader"] button:hover {
            transform: scale(1.1);
        }
    </style>
""", unsafe_allow_html=True)

# Берем ключ из секретного хранилища Streamlit
AUTH_KEY = st.secrets["AUTH_KEY"]

# ==========================================
# 2. БАЗА ДАННЫХ (SQLite)
# ==========================================
def init_db():
    conn = sqlite3.connect('my_chats.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS chats (name TEXT PRIMARY KEY)''')
    c.execute('''CREATE TABLE IF NOT EXISTS messages (chat_name TEXT, role TEXT, content TEXT)''')
    conn.commit()
    conn.close()

def get_all_chats():
    conn = sqlite3.connect('my_chats.db')
    c = conn.cursor()
    c.execute("SELECT name FROM chats")
    chats = [row[0] for row in c.fetchall()]
    conn.close()
    return chats

def create_chat(chat_name):
    conn = sqlite3.connect('my_chats.db')
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO chats (name) VALUES (?)", (chat_name,))
    conn.commit()
    conn.close()

def get_messages(chat_name):
    conn = sqlite3.connect('my_chats.db')
    c = conn.cursor()
    c.execute("SELECT role, content FROM messages WHERE chat_name = ?", (chat_name,))
    msgs = [{"role": row[0], "content": row[1]} for row in c.fetchall()]
    conn.close()
    return msgs

def save_message(chat_name, role, content):
    conn = sqlite3.connect('my_chats.db')
    c = conn.cursor()
    c.execute("INSERT INTO messages (chat_name, role, content) VALUES (?, ?, ?)", (chat_name, role, content))
    conn.commit()
    conn.close()

def rename_chat(old_name, new_name):
    conn = sqlite3.connect('my_chats.db')
    c = conn.cursor()
    c.execute("UPDATE chats SET name = ? WHERE name = ?", (new_name, old_name))
    c.execute("UPDATE messages SET chat_name = ? WHERE chat_name = ?", (new_name, old_name))
    conn.commit()
    conn.close()

def delete_chat_db(chat_name):
    conn = sqlite3.connect('my_chats.db')
    c = conn.cursor()
    c.execute("DELETE FROM chats WHERE name = ?", (chat_name,))
    c.execute("DELETE FROM messages WHERE chat_name = ?", (chat_name,))
    conn.commit()
    conn.close()

init_db()

if "current_chat" not in st.session_state:
    all_chats = get_all_chats()
    if not all_chats:
        create_chat("Новый чат")
        st.session_state.current_chat = "Новый чат"
    else:
        st.session_state.current_chat = all_chats[0]

# Инициализируем память для прикрепленной картинки
if "attached_image" not in st.session_state:
    st.session_state.attached_image = None
if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0

# ==========================================
# 3. БОКОВАЯ ПАНЕЛЬ (ТОЛЬКО ЧАТЫ)
# ==========================================
with st.sidebar:
    st.header("Мои чаты 💬")
    
    if st.button("➕ Создать новый чат", use_container_width=True):
        new_chat_name = f"Новый чат {len(get_all_chats()) + 1}"
        create_chat(new_chat_name)
        st.session_state.current_chat = new_chat_name 
        st.rerun() 

    st.write("---")
    
    chat_names = get_all_chats()
    if not chat_names:
        create_chat("Новый чат")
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
            rename_chat(st.session_state.current_chat, new_name)
            st.session_state.current_chat = new_name
            st.rerun()

    st.write("---")
    if st.button("🗑️ Удалить этот чат", use_container_width=True):
        delete_chat_db(st.session_state.current_chat)
        remaining_chats = get_all_chats()
        if remaining_chats:
            st.session_state.current_chat = remaining_chats[0]
        else:
            create_chat("Новый чат")
            st.session_state.current_chat = "Новый чат"
        st.rerun()


# ==========================================
# 4. ОСНОВНОЙ ЭКРАН И ЛОГИКА
# ==========================================
st.title(f"💬 {st.session_state.current_chat}")

for message in get_messages(st.session_state.current_chat):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Загрузчик файлов (выглядит как скрепка внизу)
uploaded_file = st.file_uploader("", type=["jpg", "jpeg", "png"], label_visibility="collapsed", key=f"up_{st.session_state.uploader_key}")

# Если пользователь выбрал файл, сохраняем его в память и показываем превью
if uploaded_file is not None:
    st.session_state.attached_image = uploaded_file

# Если картинка прикреплена, показываем её превью и кнопку удаления
if st.session_state.attached_image is not None:
    col1, col2 = st.columns([1, 10])
    with col1:
        # Показываем маленькую миниатюру
        st.image(st.session_state.attached_image, width=60)
    with col2:
        # Кнопка, чтобы убрать картинку, если передумал
        if st.button("❌ Убрать картинку", key="remove_img"):
            st.session_state.attached_image = None
            st.session_state.uploader_key += 1 # Сбрасываем скрепку
            st.rerun()

# Поле ввода текста
prompt = st.chat_input("Спроси что-нибудь...")

# --- ЛОГИКА ОТПРАВКИ ---
# Срабатывает ТОЛЬКО когда пользователь нажимает "Отправить" в поле ввода текста!
if prompt:
    
    # Автопереименование чата
    if len(get_messages(st.session_state.current_chat)) == 0 and "Новый чат" in st.session_state.current_chat:
        new_title = prompt[:20] + "..." if len(prompt) > 20 else prompt
        if st.session_state.attached_image:
             new_title = "Анализ фото"
        rename_chat(st.session_state.current_chat, new_title)
        st.session_state.current_chat = new_title

    # Сохраняем сообщение пользователя
    display_text = prompt
    if st.session_state.attached_image:
        display_text += " *(📷 с картинкой)*"
    
    with st.chat_message("user"):
        st.markdown(display_text)
    save_message(st.session_state.current_chat, "user", display_text)

    # Бот думает
    with st.chat_message("assistant"):
        with st.spinner("ИИ анализирует..."):
            try:
                internet_context = ""
                if prompt:
                    search_results = DDGS().text(prompt, max_results=3)
                    if search_results:
                        for res in search_results:
                            internet_context += f"Заголовок: {res.get('title')}\nСсылка: {res.get('href')}\nТекст: {res.get('body')}\n\n"

                secret_instruction = f"""Ты мой личный друг и крутой ИИ-помощник.
Вот результаты поиска из интернета:
{internet_context}

Твои правила:
1. Общайся живо, дружелюбно и по делу.
2. Если вопрос сложный, используй списки. Если простой — отвечай 2-3 предложениями.
3. Обязательно используй эмодзи.
4. Обязательно вставляй ссылки из поиска в формате [Название](Ссылка).
5. Если пользователь прислал картинку, подробно опиши, что на ней, и ответь на вопрос по ней.
"""
                
                with GigaChat(
                    credentials=AUTH_KEY, 
                    scope="GIGACHAT_API_PERS", 
                    model="GigaChat-2-Max", 
                    base_url="https://api.giga.chat/v1",
                    verify_ssl_certs=False
                ) as giga:
                    
                    current_messages = get_messages(st.session_state.current_chat)
                    api_messages = [{"role": "system", "content": secret_instruction}] + current_messages
                    
                    attachments = []
                    temp_path = None
                    
                    # Если в памяти есть картинка, загружаем её в GigaChat
                    if st.session_state.attached_image:
                        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
                            tmp.write(st.session_state.attached_image.getvalue())
                            temp_path = tmp.name
                        
                        with open(temp_path, "rb") as f:
                            uploaded_file_info = giga.upload_file(f)
                            attachments = [uploaded_file_info.id_] 
                    
                    response = giga.chat({
                        "messages": api_messages + [{"role": "user", "content": prompt}],
                        "attachments": attachments,
                        "max_tokens": 800,       
                        "temperature": 0.7       
                    })
                    
                    answer = response.choices[0].message.content
                    
                    st.markdown(answer)
                    save_message(st.session_state.current_chat, "assistant", answer)
                    
                    if temp_path and os.path.exists(temp_path):
                        os.remove(temp_path)
                    
                    # ОЧИЩАЕМ ПАМЯТЬ: Убираем картинку и сбрасываем скрепку
                    st.session_state.attached_image = None
                    st.session_state.uploader_key += 1
                    st.rerun()
                    
            except Exception as e:
                st.error(f"Ошибка: {e}")
