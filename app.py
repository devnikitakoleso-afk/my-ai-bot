import streamlit as st
from gigachat import GigaChat
from duckduckgo_search import DDGS

st.set_page_config(page_title="Мой ИИ-Ассистент", page_icon="🤖")

# Берем ключ из секретного хранилища Streamlit
AUTH_KEY = st.secrets["AUTH_KEY"]

# --- ИНИЦИАЛИЗАЦИЯ ПАМЯТИ ДЛЯ ЧАТОВ ---
if "chats" not in st.session_state:
    st.session_state.chats = {"Новый чат": []}
if "current_chat" not in st.session_state:
    st.session_state.current_chat = "Новый чат"

# --- БОКОВАЯ ПАНЕЛЬ (УПРАВЛЕНИЕ ЧАТАМИ) ---
with st.sidebar:
    st.header("Мои чаты 💬")
    
    # Кнопка создания нового чата
    if st.button("➕ Создать новый чат", use_container_width=True):
        new_chat_name = f"Новый чат {len(st.session_state.chats) + 1}"
        st.session_state.chats[new_chat_name] = []
        st.session_state.current_chat = new_chat_name 
        st.rerun() 

    st.write("---")
    
    # Список всех существующих чатов
    chat_names = list(st.session_state.chats.keys())
    selected_chat = st.radio("Выберите чат:", chat_names, index=chat_names.index(st.session_state.current_chat))
    
    # Переключение чатов
    if selected_chat != st.session_state.current_chat:
        st.session_state.current_chat = selected_chat
        st.rerun()

    # 👇👇👇 БЛОК ПЕРЕИМЕНОВАНИЯ ЧАТА 👇👇👇
    st.write("---")
    st.write("✏️ **Переименовать чат:**")
    
    # Поле для ввода нового имени (по умолчанию там текущее имя)
    new_name = st.text_input("Новое имя:", value=st.session_state.current_chat, label_visibility="collapsed")
    
    if st.button("Сохранить имя", use_container_width=True):
        # Проверяем, что имя не пустое и такого еще нет
        if new_name and new_name != st.session_state.current_chat and new_name not in st.session_state.chats:
            # Забираем старые сообщения и переносим в новое имя
            old_messages = st.session_state.chats.pop(st.session_state.current_chat)
            st.session_state.chats[new_name] = old_messages
            st.session_state.current_chat = new_name
            st.rerun()
    # 👆👆👆 КОНЕЦ БЛОКА ПЕРЕИМЕНОВАНИЯ 👆👆👆

# --- ОСНОВНОЙ ЭКРАН ---
st.title(f"💬 {st.session_state.current_chat}")

# Показываем сообщения текущего чата
for message in st.session_state.chats[st.session_state.current_chat]:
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
    st.session_state.chats[st.session_state.current_chat].append({"role": "user", "content": prompt})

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
                    st.session_state.chats[st.session_state.current_chat].append({"role": "assistant", "content": answer})
                    
            except Exception as e:
                st.error(f"Ошибка: {e}")
