import streamlit as st
from gigachat import GigaChat
from duckduckgo_search import DDGS

st.set_page_config(page_title="Мой ИИ-Ассистент", page_icon="🤖")

# Берем ключ из секретного хранилища Streamlit
AUTH_KEY = st.secrets["AUTH_KEY"]

with st.sidebar:
    st.header("Настройки ⚙️")
    st.write("Мозг: **GigaChat** 🧠")
    st.write("Умеет искать в интернете 🌐")
    st.write("---")
    if st.button("🗑️ Очистить чат", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

st.title("Мой ИИ-Ассистент 🌐")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Спроси что-нибудь..."):
    with st.chat_message("user"):
        st.markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("assistant"):
        with st.spinner("Думаю и ищу информацию..."):
            try:
                # 1. Поиск в интернете
                search_results = DDGS().text(prompt, max_results=3)
                internet_context = ""
                if search_results:
                    for res in search_results:
                        internet_context += f"Заголовок: {res.get('title')}\nСсылка: {res.get('href')}\nТекст: {res.get('body')}\n\n"

                # 2. НОВАЯ ИНСТРУКЦИЯ (Учим его быть болтливым и проактивным)
                secret_instruction = f"""Ты мой личный, очень общительный ИИ-помощник.
Вот результаты поиска из интернета:
{internet_context}

Твои строгие правила:
1. НИКОГДА не отвечай одним предложением. Твой ответ должен быть подробным (минимум 3-4 предложения).
2. Всегда используй списки или абзацы, чтобы ответ было легко читать.
3. Обязательно в конце ответа задай пользователю встречный вопрос по теме или предложи 2-3 идеи, что еще можно узнать или сделать по этому вопросу.
4. Обязательно вставляй ссылки из поиска в формате [Название](Ссылка).
5. Общайся дружелюбно и с энтузиазмом.
"""
                
                with GigaChat(
                    credentials=AUTH_KEY, 
                    scope="GIGACHAT_API_PERS", 
                    model="GigaChat-2",
                    base_url="https://api.giga.chat/v1",
                    verify_ssl_certs=False
                ) as giga:
                    
                    api_messages = [{"role": "system", "content": secret_instruction}] + st.session_state.messages
                    
                    # 3. ДОБАВЛЯЕМ НАСТРОЙКИ: max_tokens (длина) и temperature (креативность)
                    response = giga.chat({
                        "messages": api_messages,
                        "max_tokens": 1000,      # Разрешаем ему писать до 1000 токенов (длинно)
                        "temperature": 0.8       # Делаем его чуть более креативным
                    })
                    
                    answer = response.choices[0].message.content
                    
                    st.markdown(answer)
                    st.session_state.messages.append({"role": "assistant", "content": answer})
                    
            except Exception as e:
                st.error(f"Ошибка: {e}")
