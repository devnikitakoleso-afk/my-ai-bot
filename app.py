import streamlit as st
import sqlite3
from gigachat import GigaChat
from duckduckgo_search import DDGS

st.set_page_config(page_title="Мой ИИ-Ассистент", page_icon="🤖")

# --- КРАСИВЫЙ ДИЗАЙН (CSS) ---
st.markdown("""
    <style>
        /* 1. ГЛАВНЫЙ ФОН (Темный, с глубоким розово-пурпурным оттенком) */
        .stApp {
            background: linear-gradient(135deg, #3d0a30 0%, #1e0518 100%);
        }
        
        /* 2. БОКОВАЯ ПАНЕЛЬ (Очень темная, чтобы не сливаться с фоном) */
        [data-testid="stSidebar"] {
            background-color: #2b0318; 
            border-right: 2px solid #ec4899; /* Яркая розовая рамка */
        }
        
        /* 3. ОСНОВНОЙ ТЕКСТ (Желтый) */
        h1, h2, h3, p, span {
            color: #fde047 !important; /* Яркий желтый */
            font-family: 'Segoe UI', sans-serif;
        }
        
        /* Текст в боковой панели тоже желтый */
        [data-testid="stSidebar"] h1, 
        [data-testid="stSidebar"] h2, 
        [data-testid="stSidebar"] p, 
        [data-testid="stSidebar"] span, 
        [data-testid="stSidebar"] label {
            color: #fde047 !important;
        }
        
        /* 4. ПУЗЫРИ СООБЩЕНИЙ (Темные, полупрозрачные с розовой рамкой) */
        [data-testid="stChatMessage"] {
            background-color: rgba(61, 10, 48, 0.6); /* Темный фон */
            border-radius: 15px;
            padding: 15px;
            margin-bottom: 10px;
            border: 1px solid #ec4899;
            box-shadow: 0 4px 6px rgba(0,0,0,0.3); 
        }
        
        /* Текст внутри пузырей */
        [data-testid="stChatMessage"] p, 
        [data-testid="stChatMessage"] span {
            color: #fde047 !important; 
        }
        
        /* 5. КНОПКИ (Яркие, розово-фиолетовые) */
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
        
        /* 7. ПОЛЕ ВВОДА (Оставляем белым, как ты просил, с желтой рамкой) */
        [data-testid="stChatInput"] {
            background-color: #ffffff !important;
            border: 2px solid #fde047 !important; /* Желтая рамка */
            border-radius: 20px !important;
        }

        /* Текст внутри поля ввода - черный */
        [data-testid="stChatInput"] textarea {
            color: #000000 !important;
            caret-color: #000000 !important;
        }
        
        [data-testid="stChatInput"] textarea::placeholder {
            color: #64748b !important; 
            opacity: 1 !important;
        }
    </style>
""", unsafe_allow_html=True)
# --- ФУНКЦИИ ДЛЯ РАБОТЫ С БАЗОЙ ДАННЫХ ---
def init_db():
    # Подключаемся к файлу базы данных (если его нет, он создастся)
    conn = sqlite3.connect('my_chats.db')
    c = conn.cursor()
    # Создаем таблицу для чатов, если ее еще нет
    c.execute('''CREATE TABLE IF NOT EXISTS chats (name TEXT PRIMARY KEY)''')
    # Создаем таблицу для сообщений
    c.execute('''CREATE TABLE IF NOT EXISTS messages 
                 (chat_name TEXT, role TEXT, content TEXT)''')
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

# Запускаем создание базы при старте
init_db()

# Берем ключ из секретного хранилища Streamlit
AUTH_KEY = st.secrets["AUTH_KEY"]

# --- ИНИЦИАЛИЗАЦИЯ ПАМЯТИ ДЛЯ ЧАТОВ ---
if "current_chat" not in st.session_state:
    all_chats = get_all_chats()
    if not all_chats:
        create_chat("Новый чат")
        st.session_state.current_chat = "Новый чат"
    else:
        st.session_state.current_chat = all_chats[0]

# --- БОКОВАЯ ПАНЕЛЬ (УПРАВЛЕНИЕ ЧАТАМИ) ---
with st.sidebar:
    st.header("Мои чаты 💬")
    
    # Кнопка создания нового чата
    if st.button("➕ Создать новый чат", use_container_width=True):
        new_chat_name = f"Новый чат {len(get_all_chats()) + 1}"
        create_chat(new_chat_name) # Сохраняем в базу
        st.session_state.current_chat = new_chat_name 
        st.rerun() 

    st.write("---")
    
    # Получаем список чатов ИЗ БАЗЫ ДАННЫХ
    chat_names = get_all_chats()
    
    # Если чатов в базе нет (вдруг удалились), создаем первый
    if not chat_names:
        create_chat("Новый чат")
        chat_names = ["Новый чат"]
        st.session_state.current_chat = "Новый чат"
        
    selected_chat = st.radio("Выберите чат:", chat_names, index=chat_names.index(st.session_state.current_chat))
    
    # Переключение чатов
    if selected_chat != st.session_state.current_chat:
        st.session_state.current_chat = selected_chat
        st.rerun()

    # БЛОК ПЕРЕИМЕНОВАНИЯ (теперь работает через базу)
    st.write("---")
    st.write("✏️ **Переименовать чат:**")
    
    new_name = st.text_input("Новое имя:", value=st.session_state.current_chat, label_visibility="collapsed")
    
    if st.button("Сохранить имя", use_container_width=True):
        if new_name and new_name != st.session_state.current_chat and new_name not in chat_names:
            # Вызываем функцию переименования из базы
            rename_chat(st.session_state.current_chat, new_name)
            st.session_state.current_chat = new_name
            st.rerun()

# --- ОСНОВНОЙ ЭКРАН ---
st.title(f"💬 {st.session_state.current_chat}")

# Показываем сообщения текущего чата
for message in get_messages(st.session_state.current_chat):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Поле ввода
if prompt := st.chat_input("Спроси что-нибудь..."):
    
    # Автопереименование чата по первому вопросу (если он еще "Новый чат")
    if len(st.session_state.chats[st.session_state.current_chat]) == 0 and "Новый чат" in st.session_state.current_chat:
        new_title = prompt[:25] + "..." if len(prompt) > 25 else prompt
        old_messages = st.session_state.chats.pop(st.session_state.current_chat)
        st.session_state.chats[new_title] = old_messages
        st.session_state.current_chat = new_title

    with st.chat_message("user"):
        st.markdown(prompt)
        save_message(st.session_state.current_chat, "user", prompt)

    with st.chat_message("assistant"):
        with st.spinner("Думаю и ищу информацию..."):
            try:
                search_results = DDGS().text(prompt, max_results=3)
                internet_context = ""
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
5. В конце ответа предложи, что еще мы можем обсудить.
"""
                
                with GigaChat(
                    credentials=AUTH_KEY, 
                    scope="GIGACHAT_API_PERS", 
                    model="GigaChat-2",
                    base_url="https://api.giga.chat/v1",
                    verify_ssl_certs=False
                ) as giga:
                    
                    current_messages = st.session_state.chats[st.session_state.current_chat]
                    api_messages = [{"role": "system", "content": secret_instruction}] + current_messages
                    
                    response = giga.chat({
                        "messages": api_messages,
                        "max_tokens": 800,       
                        "temperature": 0.7       
                    })
                    
                    answer = response.choices[0].message.content
                    
                    st.markdown(answer)
                    save_message(st.session_state.current_chat, "assistant", answer)
                    
            except Exception as e:
                st.error(f"Ошибка: {e}")
