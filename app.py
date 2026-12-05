import streamlit as st
from gigachat import GigaChat
from duckduckgo_search import DDGS

st.set_page_config(page_title="Мой ИИ-Ассистент", page_icon="🤖")

# Берем ключ из секретного хранилища Streamlit
AUTH_KEY = st.secrets["AUTH_KEY"]

# --- ИНИЦИАЛИЗАЦИЯ ПАМЯТИ ДЛЯ ЧАТОВ ---
# Создаем "словарь", где будем хранить все чаты. 
# По умолчанию создаем один чат с названием "Новый чат".
if "chats" not in st.session_state:
    st.session_state.chats = {"Новый чат": []}
if "current_chat" not in st.session_state:
    st.session_state.current_chat = "Новый чат"

# --- БОКОВАЯ ПАНЕЛЬ (УПРАВЛЕНИЕ ЧАТАМИ) ---
with st.sidebar:
    st.header("Мои чаты 💬")
    
    # Кнопка создания нового чата
    if st.button("➕ Создать новый чат", use_container_width=True):
        # Придумываем имя для нового чата (например, "Новый чат 2")
        new_chat_name = f"Новый чат {len(st.session_state.chats) + 1}"
        st.session_state.chats[new_chat_name] = []
        st.session_state.current_chat = new_chat_name # Переключаемся на него
        st.rerun() # Перезагружаем страницу, чтобы обновить список

    st.write("---")
    
    # Список всех существующих чатов (кнопки-переключатели)
    chat_names = list(st.session_state.chats.keys())
    
    # Используем радио-кнопки для выбора чата (выглядит как список)
    selected_chat = st.radio("Выберите чат:", chat_names, index=chat_names.index(st.session_state.current_chat))
    
    # Если пользователь выбрал другой чат, переключаемся на него
    if selected_chat != st.session_state.current_chat:
        st.session_state.current_chat = selected_chat
        st.rerun()

# --- ОСНОВНОЙ ЭКРАН ---
# Заголовок меняется в зависимости от названия чата
st.title(f"💬 {st.session_state.current_chat}")

# Показываем сообщения ТОЛЬКО текущего чата
for message in st.session_state.chats[st.session_state.current_chat]:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Поле ввода
if prompt := st.chat_input("Спроси что-нибудь..."):
    
    # --- МАГИЯ АВТОПЕРЕИМЕНОВАНИЯ ---
    # Если это первое сообщение в чате, называем чат по первым 25 символам вопроса
    if len(st.session_state.chats[st.session_state.current_chat]) == 0 and "Новый чат" in st.session_state.current_chat:
        # Обрезаем текст, чтобы название не было слишком длинным
        new_title = prompt[:25] + "..." if len(prompt) > 25 else prompt
        
        # Меняем название чата в словаре (удаляем старый, добавляем новый)
        old_messages = st.session_state.chats.pop(st.session_state.current_chat)
        st.session_state.chats[new_title] = old_messages
        st.session_state.current_chat = new_title

    # Сохраняем и показываем сообщение пользователя в ТЕКУЩИЙ чат
    with st.chat_message("user"):
        st.markdown(prompt)
    st.session_state.chats[st.session_state.current_chat].append({"role": "user", "content": prompt})

    # Бот думает
    with st.chat_message("assistant"):
        with st.spinner("Думаю и ищу информацию..."):
            try:
                # Поиск в интернете
                search_results = DDGS().text(prompt, max_results=3)
                internet_context = ""
                if search_results:
                    for res in search_results:
                        internet_context += f"Заголовок: {res.get('title')}\nСсылка: {res.get('href')}\nТекст: {res.get('body')}\n\n"

                secret_instruction = f"""Ты мой личный друг и крутой ИИ-помощник.
Вот результаты поиска из интернета:
{internet_context}

Твои правила:
1. Общайся живо, дружелюбно и по делу. Не пиши как скучная энциклопедия!
2. Если вопрос сложный, используй списки. Если простой — отвечай 2-3 предложениями.
3. Обязательно используй эмодзи, чтобы делать ответ ярче (но не перебарщивай).
4. Обязательно вставляй ссылки из поиска в формате [Название](Ссылка).
5. В конце ответа, если уместно, коротко предложи, что еще мы можем обсудить по этой теме.
"""
                
                with GigaChat(
                    credentials=AUTH_KEY, 
                    scope="GIGACHAT_API_PERS", 
                    model="GigaChat-2",
                    base_url="https://api.giga.chat/v1",
                    verify_ssl_certs=False
                ) as giga:
                    
                    # Передаем историю ТОЛЬКО текущего чата
                    current_messages = st.session_state.chats[st.session_state.current_chat]
                    api_messages = [{"role": "system", "content": secret_instruction}] + current_messages
                    
                    response = giga.chat({
                        "messages": api_messages,
                        "max_tokens": 800,       
                        "temperature": 0.7       
                    })
                    
                    answer = response.choices[0].message.content
                    
                    st.markdown(answer)
                    # Сохраняем ответ бота в текущий чат
                    st.session_state.chats[st.session_state.current_chat].append({"role": "assistant", "content": answer})
                    
            except Exception as e:
                st.error(f"Ошибка: {e}")
