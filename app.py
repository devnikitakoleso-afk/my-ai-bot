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
        /* ... (весь твой предыдущий CSS для фона, пузырей и кнопок) ... */
        
        /* --- СТИЛИ ДЛЯ КНОПКИ-СКРЕПКИ --- */
        /* Прячем стандартную надпись "Drag and drop..." */
        [data-testid="stFileUploaderDropzone"] > div:first-child {
            display: none;
        }
        /* Прячем имя загруженного файла и крестик */
        [data-testid="stFileUploaderFileName"], 
        [data-testid="stFileUploader"] button[title="Clear file"] {
            display: none !important;
        }
        /* Делаем саму кнопку компактной и похожей на скрепку */
        [data-testid="stFileUploader"] > div:nth-child(1) > div:nth-child(1) {
            min-height: 0;
            padding: 0;
        }
        [data-testid="stFileUploader"] button {
            background-color: transparent !important;
            color: #fde047 !important; /* Желтый цвет, как у текста */
            border: none;
            font-size: 24px; /* Размер иконки */
            padding: 0 5px;
        }
        /* Убираем рамку у самого контейнера загрузки */
        [data-testid="stFileUploader"] > div {
            border: none !important;
            background: transparent !important;
        }
    </style>
""", unsafe_allow_html=True)

# Берем ключ из секретного хранилища Streamlit
AUTH_KEY = st.secrets["AUTH_KEY"]

# ==========================================
# 2. БАЗА ДАННЫХ (SQLite)
# ==========================================
# ... (функции init_db, get_all_chats и т.д. остаются без изменений) ...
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


# ==========================================
# 3. БОКОВАЯ ПАНЕЛЬ (ТОЛЬКО ЧАТЫ)
# ==========================================
with st.sidebar:
    st.header("Мои чаты 💬")
    
    # Кнопка создания нового чата
    if st.button("➕ Создать новый чат", use_container_width=True):
        new_chat_name = f"Новый чат {len(get_all_chats()) + 1}"
        create_chat(new_chat_name)
        st.session_state.current_chat = new_chat_name 
        st.rerun() 

    st.write("---")
    
    # Список чатов
    chat_names = get_all_chats()
    if not chat_names:
        create_chat("Новый чат")
        chat_names = ["Новый чат"]
        st.session_state.current_chat = "Новый чат"
        
    selected_chat = st.radio("Выберите чат:", chat_names, index=chat_names.index(st.session_state.current_chat))
    
    if selected_chat != st.session_state.current_chat:
        st.session_state.current_chat = selected_chat
        st.rerun()

    # Переименование
    st.write("---")
    st.write("✏️ **Переименовать:**")
    new_name = st.text_input("Новое имя:", value=st.session_state.current_chat, label_visibility="collapsed")
    
    if st.button("Сохранить имя", use_container_width=True):
        if new_name and new_name != st.session_state.current_chat and new_name not in chat_names:
            rename_chat(st.session_state.current_chat, new_name)
            st.session_state.current_chat = new_name
            st.rerun()

    # Удаление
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

# Показываем сообщения
for message in get_messages(st.session_state.current_chat):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 👇👇👇 КНОПКА-СКРЕПКА И ПОЛЕ ВВОДА В ОДНОМ РЯДУ 👇👇👇
col1, col2 = st.columns([1, 15])

with col1:
    # Убираем надпись "Прикрепить картинку", оставляем только кнопку
    uploaded_file = st.file_uploader("", type=["jpg", "jpeg", "png"], label_visibility="collapsed", key="file_uploader")

with col2:
    prompt = st.chat_input("Спроси что-нибудь...")

# Если есть и текст, и картинка, или только картинка — обрабатываем
if prompt or uploaded_file:
    
    # Автопереименование
    if len(get_messages(st.session_state.current_chat)) == 0 and "Новый чат" in st.session_state.current_chat:
        new_title = prompt[:20] + "..." if len(prompt) > 20 else prompt
        if uploaded_file:
             new_title = "Анализ картинки"
        rename_chat(st.session_state.current_chat, new_title)
        st.session_state.current_chat = new_title

    # Сохраняем сообщение пользователя (текст может быть пустым, если отправлена только картинка)
    display_text = prompt if prompt else ""
    if uploaded_file:
        display_text += " *(📷 с картинкой)*"
    
    with st.chat_message("user"):
        st.markdown(display_text if display_text else "*(Отправлена картинка)*")
    save_message(st.session_state.current_chat, "user", display_text)

    # Бот думает
    with st.chat_message("assistant"):
        with st.spinner("ИИ анализирует..."):
            try:
                # Поиск в интернете (только если есть текст)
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
                    # Если текст пустой, передаем хотя бы пробел, чтобы API не ругался
                    api_messages = [{"role": "system", "content": secret_instruction}] + current_messages
                    
                    attachments = []
                    temp_path = None
                    
                    if uploaded_file:
                        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
                            tmp.write(uploaded_file.getvalue())
                            temp_path = tmp.name
                        
                        with open(temp_path, "rb") as f:
                            # ИСПРАВЛЕНИЕ ОШИБКИ: используем id_, а не id
                            uploaded_file_info = giga.upload_file(f)
                            attachments = [uploaded_file_info.id_] 
                    
                    # Если есть картинка, но нет текста, добавляем пустую строку для запроса
                    final_prompt = prompt if prompt else "Опиши эту картинку."
                    
                    response = giga.chat({
                        "messages": api_messages + [{"role": "user", "content": final_prompt}],
                        "attachments": attachments,
                        "max_tokens": 800,       
                        "temperature": 0.7       
                    })
                    
                    answer = response.choices[0].message.content
                    
                    st.markdown(answer)
                    save_message(st.session_state.current_chat, "assistant", answer)
                    
                    if temp_path and os.path.exists(temp_path):
                        os.remove(temp_path)
                    
                    # Перезагружаем, чтобы сбросить картинку
                    if uploaded_file:
                        st.rerun()
                    
            except Exception as e:
                st.error(f"Ошибка: {e}")
