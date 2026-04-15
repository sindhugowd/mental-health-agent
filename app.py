import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
from langchain_groq import ChatGroq

# ------------------ CONFIG ------------------
st.set_page_config(page_title="Mental Health Agent", page_icon="🧠", layout="wide")

# ------------------ DATABASE ------------------
conn = sqlite3.connect("app.db", check_same_thread=False)
c = conn.cursor()
c.execute("CREATE TABLE IF NOT EXISTS users (username TEXT, password TEXT)")
c.execute("CREATE TABLE IF NOT EXISTS moods (username TEXT, mood TEXT, time TEXT)")
conn.commit()

# ------------------ LLM ------------------
llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0.6)

# ------------------ SESSION ------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""

if "messages" not in st.session_state:
    st.session_state.messages = []

if "mood" not in st.session_state:
    st.session_state.mood = "neutral"

if "theme" not in st.session_state:
    st.session_state.theme = "light"

# ------------------ THEME ------------------
st.sidebar.markdown("### 🎨 Theme")
if st.sidebar.toggle("Dark Mode"):
    st.session_state.theme = "dark"
else:
    st.session_state.theme = "light"

if st.session_state.theme == "dark":
    bg = "#0e1117"
    card = "#1c1f2e"
    text = "white"
else:
    bg = "#f5f7fa"
    card = "white"
    text = "black"

st.markdown(f"""
<style>
.stApp {{
    background-color: {bg};
    color: {text};
}}
.card {{
    background: {card};
    padding: 15px;
    border-radius: 12px;
    box-shadow: 0px 2px 10px rgba(0,0,0,0.1);
}}
</style>
""", unsafe_allow_html=True)

# ------------------ 🧠 SMART MEMORY FUNCTION ------------------
def get_mood_by_time(user, input_text):
    try:
        cleaned = input_text.strip()

        c.execute("""
            SELECT mood, time FROM moods
            WHERE username=? AND time LIKE ?
            ORDER BY time DESC
            LIMIT 1
        """, (user, f"%{cleaned}%"))

        result = c.fetchone()

        if result:
            mood, time = result
            return f"🧠 At {time}, you were feeling {mood} 😊"

    except Exception as e:
        print("Error:", e)

    return None

# ------------------ LOGIN ------------------
if not st.session_state.logged_in:

    st.markdown("""
    <div class="card">
    <h1>🧠 Mental Health Agent</h1>
    <p>Login to continue</p>
    </div>
    """, unsafe_allow_html=True)

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Login"):
            c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
            if c.fetchone():
                st.session_state.logged_in = True
                st.session_state.username = username
                st.rerun()

    with col2:
        if st.button("Guest"):
            st.session_state.logged_in = True
            st.session_state.username = "Guest"
            st.rerun()

# ------------------ MAIN APP ------------------
else:

    st.sidebar.title("⚙️ Menu")

    menu = st.sidebar.selectbox("Go to", [
        "💬 Chat",
        "😊 Mood Tracking",
        "📊 Dashboard",
        "🚪 Logout"
    ])

    # ------------------ CHAT ------------------
    if menu == "💬 Chat":

        st.markdown(f"""
        <div class="card">
            <h1>🧠 Mental Health Agent</h1>
            <p>Welcome {st.session_state.username} 👋</p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("### 💡 Try these:")

        col1, col2, col3 = st.columns(3)

        if col1.button("😔 I feel stressed"):
            st.session_state.quick_msg = "I feel stressed"

        if col2.button("😞 I feel lonely"):
            st.session_state.quick_msg = "I feel lonely"

        if col3.button("😊 I feel happy"):
            st.session_state.quick_msg = "I feel happy"

        st.markdown("---")

        # Chat display
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(f"<div class='card'>{msg['content']}</div>", unsafe_allow_html=True)

        user_input = st.chat_input("Type your thoughts...")

        if "quick_msg" in st.session_state:
            user_input = st.session_state.pop("quick_msg")

        if user_input:

            # Save user message
            st.session_state.messages.append({
                "role": "user",
                "content": user_input
            })

            # 🧠 MEMORY CHECK
            memory_response = get_mood_by_time(st.session_state.username, user_input)

            if memory_response:
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": memory_response
                })
                st.rerun()

            # 🤖 NORMAL AI
            mood = st.session_state.mood

            if mood == "happy":
                prompt = f"User is happy. Be cheerful.\nUser: {user_input}"
            elif mood == "sad":
                prompt = f"User is sad. Be supportive.\nUser: {user_input}"
            else:
                prompt = f"User is neutral.\nUser: {user_input}"

            with st.spinner("Thinking... 🤖"):
                response = llm.invoke(prompt)

            reply = response.content

            st.session_state.messages.append({
                "role": "assistant",
                "content": reply
            })

            st.rerun()

    # ------------------ MOOD ------------------
    elif menu == "😊 Mood Tracking":

        st.subheader("😊 Select Your Mood")

        col1, col2, col3 = st.columns(3)

        if col1.button("😊 Happy"):
            st.session_state.mood = "happy"
            st.success("Nice to see you happy 😊")

        if col2.button("😐 Neutral"):
            st.session_state.mood = "neutral"

        if col3.button("😔 Sad"):
            st.session_state.mood = "sad"
            st.warning("I'm here for you 💙")

        st.markdown(f"### Current Mood: {st.session_state.mood}")

        if st.button("Save Mood"):
            time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            c.execute("INSERT INTO moods VALUES (?, ?, ?)",
                      (st.session_state.username, st.session_state.mood, time))
            conn.commit()
            st.success("Mood saved!")

    # ------------------ DASHBOARD ------------------
    elif menu == "📊 Dashboard":

        st.subheader("📊 Dashboard Overview")

        c.execute("SELECT mood, time FROM moods WHERE username=?",
                  (st.session_state.username,))
        data = c.fetchall()

        if data:

            df = pd.DataFrame(data, columns=["Mood", "Time"])

            col1, col2, col3 = st.columns(3)

            col1.metric("😊 Happy", df[df["Mood"]=="happy"].shape[0])
            col2.metric("😐 Neutral", df[df["Mood"]=="neutral"].shape[0])
            col3.metric("😔 Sad", df[df["Mood"]=="sad"].shape[0])

            st.markdown("---")

            df["Time"] = pd.to_datetime(df["Time"])
            df = df.sort_values("Time")

            mood_map = {"sad": 0, "neutral": 1, "happy": 2}
            df["Mood_Value"] = df["Mood"].map(mood_map)

            st.line_chart(df.set_index("Time")["Mood_Value"])

            st.markdown("### 🧠 Mood Scale")

            col1, col2, col3 = st.columns(3)
            col1.markdown("<div class='card'>😔 Low</div>", unsafe_allow_html=True)
            col2.markdown("<div class='card'>😐 Medium</div>", unsafe_allow_html=True)
            col3.markdown("<div class='card'>😊 High</div>", unsafe_allow_html=True)

            st.markdown("---")

            st.subheader("Recent Activity")
            for row in df.tail(5).iloc[::-1].values:
                st.write(f"{row[0]} — {row[1]}")

        else:
            st.warning("No data yet")

    # ------------------ LOGOUT ------------------
    elif menu == "🚪 Logout":
        st.session_state.logged_in = False
        st.session_state.messages = []
        st.rerun()