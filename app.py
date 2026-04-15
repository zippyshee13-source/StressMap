import streamlit as st
import pandas as pd
import os
from datetime import datetime, timedelta
import altair as alt
import hashlib
import calendar
from textblob import TextBlob
import random

# ---------------- PAGE ----------------
st.set_page_config(page_title="StressMap", layout="wide")

# ---------------- FILES ----------------
USER_FILE = "users.csv"
DATA_FILE = "data.csv"
MSG_FILE = "messages.csv"
PERIOD_FILE = "period_history.csv"
GROUP_SESSIONS_FILE = "group_sessions.csv"
SESSION_ATTENDEES_FILE = "session_attendees.csv"
TIPS_FILE = "wellness_tips.csv"
COUNSELLOR_NOTES_FILE = "counsellor_notes.csv"

# ---------------- INIT FILES ----------------
for file, cols in [
    (USER_FILE, ["username","password","role","gender","date_joined","streak","last_checkin_date"]),
    (DATA_FILE, ["username","mood","sleep","pressure","stress","journal","date"]),
    (MSG_FILE, ["to","from","message","date","read"]),
    (PERIOD_FILE, ["username","last_period","cycle_length","date"]),
    (GROUP_SESSIONS_FILE, ["session_id","title","description","counsellor","date","time","max_participants","current_participants","status"]),
    (SESSION_ATTENDEES_FILE, ["session_id","username","joined_date"]),
    (TIPS_FILE, ["tip"]),
    (COUNSELLOR_NOTES_FILE, ["counsellor","individual","note","date"])
]:
    if not os.path.exists(file):
        pd.DataFrame(columns=cols).to_csv(file, index=False)

# ---------------- LOAD ----------------
users = pd.read_csv(USER_FILE)
data = pd.read_csv(DATA_FILE)
messages = pd.read_csv(MSG_FILE)
period_history = pd.read_csv(PERIOD_FILE)
group_sessions = pd.read_csv(GROUP_SESSIONS_FILE)
session_attendees = pd.read_csv(SESSION_ATTENDEES_FILE)
tips = pd.read_csv(TIPS_FILE)
counsellor_notes = pd.read_csv(COUNSELLOR_NOTES_FILE)

# Ensure date columns are datetime
for df, col in [(messages, "date"), (data, "date"), (period_history, "date"), (group_sessions, "date"), (session_attendees, "joined_date"), (counsellor_notes, "date")]:
    if col in df.columns:
        df[col] = pd.to_datetime(df[col], errors="coerce")

if "date_joined" in users.columns:
    users["date_joined"] = pd.to_datetime(users["date_joined"], errors="coerce")
if "last_checkin_date" in users.columns:
    users["last_checkin_date"] = pd.to_datetime(users["last_checkin_date"], errors="coerce")

# ---------------- SEED WELLNESS TIPS IF EMPTY ----------------
if tips.empty:
    default_tips = [
        "Take a deep breath. You're doing great.",
        "It's okay to not be okay. Reach out if you need to.",
        "Small steps every day lead to big changes.",
        "Rest is productive. Take a break when you need it.",
        "You are not alone. Many care about you.",
        "Name three things you're grateful for today.",
        "Drink a glass of water and stretch.",
        "Close your eyes and take five slow breaths.",
        "You have survived every difficult day so far.",
        "Be kind to yourself today."
    ]
    for tip in default_tips:
        tips.loc[len(tips)] = [tip]
    tips.to_csv(TIPS_FILE, index=False)

# ---------------- SESSION ----------------
if "user" not in st.session_state:
    st.session_state.user = None
if "show_dashboard" not in st.session_state:
    st.session_state.show_dashboard = False
if "selected_chat_user" not in st.session_state:
    st.session_state.selected_chat_user = None

# ---------------- HELPERS ----------------
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def save_users():
    users.to_csv(USER_FILE, index=False)

def save_data():
    data.to_csv(DATA_FILE, index=False)

def save_msgs():
    messages.to_csv(MSG_FILE, index=False)

def save_period_history():
    period_history.to_csv(PERIOD_FILE, index=False)

def save_group_sessions():
    group_sessions.to_csv(GROUP_SESSIONS_FILE, index=False)

def save_session_attendees():
    session_attendees.to_csv(SESSION_ATTENDEES_FILE, index=False)

def save_counsellor_notes():
    counsellor_notes.to_csv(COUNSELLOR_NOTES_FILE, index=False)

def calculate_streak(username):
    user_data = data[data["username"] == username].sort_values("date", ascending=False)
    if user_data.empty:
        return 0
    streak = 0
    current_date = datetime.now().date()
    last_date = user_data.iloc[0]["date"].date()
    if last_date == current_date:
        streak = 1
        check_dates = user_data["date"].dt.date.unique()
        for i in range(1, len(check_dates)):
            if (current_date - timedelta(days=i)) in check_dates:
                streak += 1
            else:
                break
    return streak

def get_unread_count(username):
    return len(messages[(messages["to"] == username) & (messages["read"] != True)])

def mark_messages_read(username, sender):
    messages.loc[(messages["to"] == username) & (messages["from"] == sender), "read"] = True
    save_msgs()

def analyze_sentiment(text):
    if not text or text.strip() == "":
        return 0
    return TextBlob(text).sentiment.polarity

def get_random_tip():
    if tips.empty:
        return "Stay strong. You've got this."
    return tips.sample(1).iloc[0]["tip"]

def get_mood_color(mood):
    mood_colors = {
        "Happy": "#2ecc71",   # green
        "Neutral": "#f1c40f", # yellow
        "Sad": "#3498db",     # blue
        "Stressed": "#e74c3c" # red
    }
    return mood_colors.get(mood, "#95a5a6")

def show_mood_calendar(username, year, month):
    """Display a calendar grid with mood colors for the given user"""
    # Get all check-ins for this user
    user_data = data[data["username"] == username].copy()
    if user_data.empty:
        st.info("No check-in data to display in calendar.")
        return
    
    user_data["date_only"] = user_data["date"].dt.date
    # Create a dict of mood for each date
    mood_by_date = user_data.set_index("date_only")["mood"].to_dict()
    
    # Get calendar for the month
    cal = calendar.monthcalendar(year, month)
    # Month name
    month_name = calendar.month_name[month]
    st.subheader(f"📅 Mood Calendar - {month_name} {year}")
    
    # Create header row
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    cols_header = st.columns(7)
    for i, day in enumerate(days):
        cols_header[i].markdown(f"**{day}**")
    
    # Display each week
    for week in cal:
        cols = st.columns(7)
        for i, day in enumerate(week):
            if day == 0:
                cols[i].write("")
            else:
                date_obj = datetime(year, month, day).date()
                mood = mood_by_date.get(date_obj, None)
                if mood:
                    color = get_mood_color(mood)
                    cols[i].markdown(f"<div style='background-color:{color}; padding:10px; text-align:center; border-radius:5px;'>{day}<br><small>{mood[:3]}</small></div>", unsafe_allow_html=True)
                else:
                    cols[i].markdown(f"<div style='background-color:#ecf0f1; padding:10px; text-align:center; border-radius:5px;'>{day}</div>", unsafe_allow_html=True)
    st.caption("Colors: 😊 Happy | 😐 Neutral | 😢 Sad | 😫 Stressed")

stress_map = {"Low":1, "Moderate":2, "High":3}

def create_default_admin():
    if len(users[users["role"].str.lower() == "admin"]) == 0:
        users.loc[len(users)] = ["admin", hash_password("admin123"), "Admin", "Prefer not to say", datetime.now(), 0, None]
        save_users()

create_default_admin()

# ---------------- HOME ----------------
if st.session_state.user is None and not st.session_state.show_dashboard:
    st.title("💙 StressMap")
    st.subheader("A warm space for your mental wellness 🌿")
    if len(users[users["role"].str.lower() == "admin"]) > 0:
        st.info("🔐 **Demo Admin Account:** Username: `admin` | Password: `admin123`")

    option = st.selectbox("Choose:", ["Login","Sign Up","Guest"])

    if option == "Login":
        with st.form("login_form"):
            u = st.text_input("Username")
            p = st.text_input("Password", type="password")
            if st.form_submit_button("Login"):
                user_row = users[users["username"]==u]
                if not user_row.empty:
                    stored = user_row.iloc[0]["password"]
                    hashed = hash_password(p)
                    if stored == p or stored == hashed:
                        if stored == p:
                            users.loc[users["username"]==u, "password"] = hashed
                            save_users()
                            st.info("Password upgraded. Please log in again.")
                            st.rerun()
                        else:
                            st.session_state.user = user_row.iloc[0].to_dict()
                            st.session_state.show_dashboard = True
                            st.rerun()
                    else:
                        st.error("Invalid login")
                else:
                    st.error("Invalid login")

    elif option == "Sign Up":
        new_u = st.text_input("Username")
        new_p = st.text_input("Password", type="password")
        gender = st.selectbox("Gender", ["Male","Female","Prefer not to say",""])
        role = st.selectbox("Role", ["Individual","Counsellor"])
        if st.button("Create Account"):
            if new_u in users["username"].values:
                st.error("Username exists")
            else:
                users.loc[len(users)] = [new_u, hash_password(new_p), role, gender, datetime.now(), 0, None]
                save_users()
                st.session_state.user = {"username": new_u, "password": hash_password(new_p), "role": role, "gender": gender}
                st.session_state.show_dashboard = True
                st.rerun()

    elif option == "Guest":
        if st.button("Continue as Guest"):
            st.session_state.user = {"username":"Guest","role":"Individual","gender":""}
            st.session_state.show_dashboard = True
            st.rerun()

# ---------------- MAIN ----------------
if st.session_state.user is not None and st.session_state.show_dashboard:
    user = st.session_state.user
    role = user["role"].lower()
    gender_value = user.get("gender", "")
    gender_display = "" if pd.isna(gender_value) else str(gender_value).strip()
    unread_count = get_unread_count(user["username"])

    # Sidebar
    with st.sidebar:
        col1, col2 = st.columns([3,1])
        with col1:
            st.write(f"**Logged in as:** {user['username']}")
            st.write(f"**Role:** {user['role']}")
        with col2:
            st.markdown(f"### 📬 {'🔴'+str(unread_count) if unread_count>0 else ''}")
        if role == "individual":
            streak = calculate_streak(user["username"])
            if streak > 0:
                st.success(f"🔥 Current Streak: {streak} days!")
                if streak >= 7:
                    st.balloons()
                    st.success("🎉 7-Day Streak Unlocked!")
        st.markdown("---")
        with st.form("logout_form"):
            if st.form_submit_button("Logout", use_container_width=True):
                st.session_state.user = None
                st.session_state.show_dashboard = False
                st.rerun()

    # ---------------- INDIVIDUAL DASHBOARD ----------------
    if role == "individual":
        st.title("🌿 Your Personalized Wellness Dashboard")
        
        # Daily Wellness Tip
        st.info(f"💡 **Daily Wellness Tip:** {get_random_tip()}")
        
        # Crisis buttons
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🚨 I NEED HELP NOW", type="primary", use_container_width=True):
                st.error("📞 988 Suicide & Crisis Lifeline | Text HOME to 741741 | Emergency 911")
        with col2:
            if st.button("📞 Talk to Someone", use_container_width=True):
                st.info("Warmline: 1-888-692-9355 | Message your counsellor")
        
        st.markdown("---")
        st.write(f"Gender: {gender_display if gender_display else 'Not specified'}")
        
        streak = calculate_streak(user["username"])
        if streak >= 7:
            st.success(f"🏆 LEGENDARY: {streak} day streak! 🏆")
        elif streak >= 3:
            st.info(f"⭐ On a roll! {streak} day streak! ⭐")
        
        st.markdown("---")
        
        # Crisis Safety Plan
        with st.expander("🛡️ Crisis Safety Plan"):
            st.write("1. Safe space 🏡  2. Trusted person ☎️  3. Grounding ✋  4. Professional help 💙")
            st.info("You are not alone.")
        
        # Breathing exercise
        st.markdown("### 🌬️ Breathing Exercise")
        breath_duration = st.slider("Duration (seconds)", 3, 8, 4)
        if st.button("Start Breathing Exercise"):
            st.info(f"Breathe in {breath_duration}s → hold → breathe out")
        
        st.markdown("---")
        
        # ---------- GENDER-SPECIFIC SECTIONS ----------
        if gender_display.lower() == "female":
            # Period Tracker
            st.subheader("🌸 Period Tracker")
            user_periods = period_history[period_history["username"]==user["username"]]
            last_period_default = user_periods["last_period"].max() if not user_periods.empty else datetime.today().date()
            cycle_length_default = user_periods["cycle_length"].iloc[-1] if not user_periods.empty else 28
            last_period = st.date_input("Last Period Date", value=pd.to_datetime(last_period_default))
            cycle_length = st.number_input("Cycle Length (days)", 20, 40, int(cycle_length_default))
            if last_period:
                next_period = last_period + timedelta(days=cycle_length)
                st.success(f"Next Period: {next_period}")
                fertile_start = last_period + timedelta(days=cycle_length-14)
                fertile_end = fertile_start + timedelta(days=5)
                st.info(f"Fertile Window: {fertile_start} → {fertile_end}")
                period_history.loc[len(period_history)] = [user['username'], last_period, cycle_length, datetime.now()]
                save_period_history()
            period_feeling = st.selectbox("How are you feeling today?", ["Normal","Cramps","Mood Swings","Fatigued","Other"])
            if period_feeling != "Normal":
                st.warning(f"Feeling {period_feeling} – take care")
            st.markdown("---")
            
            # Daily Check-in
            st.subheader("📝 Daily Check-in")
            mood = st.selectbox("Mood", ["Happy","Neutral","Sad","Stressed"])
            sleep = st.slider("Sleep hours", 0, 12, 6)
            pressure = st.selectbox("Pressure", ["Low","Medium","High"])
            journal = st.text_area("Journal entry (optional)")
            if st.button("Submit Check-in", type="primary"):
                stress = "Low"
                if mood in ["Sad","Stressed"] and sleep < 5:
                    stress = "High"
                elif pressure == "High":
                    stress = "Moderate"
                if journal and analyze_sentiment(journal) < -0.5:
                    st.warning("Your journal seems concerning – reach out to counsellor.")
                data.loc[len(data)] = [user["username"], mood, sleep, pressure, stress, journal, datetime.now()]
                new_streak = calculate_streak(user["username"]) + 1
                users.loc[users["username"]==user["username"], "streak"] = new_streak
                users.loc[users["username"]==user["username"], "last_checkin_date"] = datetime.now()
                save_users()
                save_data()
                st.success(f"Submitted! Stress: {stress}")
                if new_streak >= 7:
                    st.balloons()
                    st.success("7-day streak badge!")
                st.rerun()
        
        elif gender_display.lower() == "male":
            st.subheader("💪 The Forge — Daily Check-in")
            st.markdown("*Track your mental stamina and sharpen your mind.*")
            col1, col2 = st.columns(2)
            with col1:
                mood = st.selectbox("Mood", ["Happy","Neutral","Sad","Stressed"], key="male_mood")
                sleep = st.slider("Sleep hours", 0, 12, 6, key="male_sleep")
            with col2:
                pressure = st.selectbox("Pressure", ["Low","Medium","High"], key="male_pressure")
                irritability = st.slider("Irritability (1-10)", 1, 10, 5, key="male_irritability")
            journal = st.text_area("Log your actions, thoughts, or reflections", key="male_journal")
            if st.button("Submit Check-in", type="primary", key="male_submit"):
                stress = "Low"
                if mood in ["Sad","Stressed"] and sleep < 5:
                    stress = "High"
                elif pressure == "High":
                    stress = "Moderate"
                if irritability > 7:
                    journal = f"[High irritability: {irritability}/10] " + journal
                if journal and analyze_sentiment(journal) < -0.5:
                    st.warning("Your journal seems concerning – reach out to counsellor.")
                data.loc[len(data)] = [user["username"], mood, sleep, pressure, stress, journal, datetime.now()]
                new_streak = calculate_streak(user["username"]) + 1
                users.loc[users["username"]==user["username"], "streak"] = new_streak
                users.loc[users["username"]==user["username"], "last_checkin_date"] = datetime.now()
                save_users()
                save_data()
                st.success(f"Forge entry recorded! Stress: {stress}")
                if new_streak >= 7:
                    st.balloons()
                    st.success(f"{new_streak} day streak! Forge master!")
                st.rerun()
        
        else:
            st.subheader("🧘 General Wellness Check-in")
            dysphoria = st.selectbox("How are you feeling today?", ["Good","Okay","Tired","Stressed","Other"])
            hrt_log = st.text_input("HRT medication log (optional)")
            if dysphoria not in ["Good","Okay"]:
                st.warning(f"Feeling {dysphoria} – consider self-care")
            st.markdown("---")
            st.subheader("📝 Daily Check-in")
            mood = st.selectbox("Mood", ["Happy","Neutral","Sad","Stressed"], key="other_mood")
            sleep = st.slider("Sleep hours", 0, 12, 6, key="other_sleep")
            pressure = st.selectbox("Pressure", ["Low","Medium","High"], key="other_pressure")
            journal = st.text_area("Journal entry", key="other_journal")
            if st.button("Submit Check-in", type="primary", key="other_submit"):
                stress = "Low"
                if mood in ["Sad","Stressed"] and sleep < 5:
                    stress = "High"
                elif pressure == "High":
                    stress = "Moderate"
                if journal and analyze_sentiment(journal) < -0.5:
                    st.warning("Journal seems concerning – reach out to counsellor.")
                data.loc[len(data)] = [user["username"], mood, sleep, pressure, stress, journal, datetime.now()]
                new_streak = calculate_streak(user["username"]) + 1
                users.loc[users["username"]==user["username"], "streak"] = new_streak
                users.loc[users["username"]==user["username"], "last_checkin_date"] = datetime.now()
                save_users()
                save_data()
                st.success(f"Submitted! Stress: {stress}")
                if new_streak >= 7:
                    st.balloons()
                    st.success("7-day streak badge!")
                st.rerun()
        
        # ---------- Mood Calendar (new feature) ----------
        st.markdown("---")
        today = datetime.now()
        col1, col2 = st.columns(2)
        with col1:
            year = st.number_input("Year", min_value=2020, max_value=2030, value=today.year, key="cal_year")
        with col2:
            month = st.selectbox("Month", range(1,13), index=today.month-1, format_func=lambda x: calendar.month_name[x])
        show_mood_calendar(user["username"], year, month)
        
        # ---------- Stress Trend Chart ----------
        st.subheader("📈 Your Stress Trend (Last 7 entries)")
        user_data = data[data["username"]==user["username"]]
        if not user_data.empty:
            chart_data = user_data.tail(7).copy()
            chart_data["StressNumeric"] = chart_data["stress"].map(stress_map)
            chart_data["entry"] = range(1, len(chart_data)+1)
            chart = alt.Chart(chart_data).mark_line(point=True).encode(
                x="entry", y=alt.Y("StressNumeric", scale=alt.Scale(domain=[0,3])),
                color=alt.Color("stress", scale=alt.Scale(domain=["Low","Moderate","High"], range=["green","orange","red"])),
                tooltip=["date","stress","mood","journal"]
            ).properties(height=300)
            st.altair_chart(chart, use_container_width=True)
            if st.button("📥 Export My Data"):
                st.download_button("Download CSV", user_data.to_csv(index=False), f"{user['username']}_data.csv")
        else:
            st.info("No check-in data yet. Submit your first entry above.")
        
        # ---------- Group Therapy Sessions ----------
        st.markdown("---")
        st.subheader("👥 Group Therapy Sessions")
        available = group_sessions[(group_sessions["status"]=="active") & (group_sessions["current_participants"] < group_sessions["max_participants"])]
        if not available.empty:
            for _, s in available.iterrows():
                with st.expander(f"📅 {s['title']} - {s['date'].date()} at {s['time']}"):
                    st.write(s['description'])
                    st.write(f"👤 Counsellor: {s['counsellor']}")
                    st.write(f"Spots: {s['max_participants'] - s['current_participants']}/{s['max_participants']}")
                    already = len(session_attendees[(session_attendees["session_id"]==s["session_id"]) & (session_attendees["username"]==user["username"])]) > 0
                    if not already and s['current_participants'] < s['max_participants']:
                        if st.button("Join Session", key=f"join_{s['session_id']}"):
                            session_attendees.loc[len(session_attendees)] = [s["session_id"], user["username"], datetime.now()]
                            group_sessions.loc[group_sessions["session_id"]==s["session_id"], "current_participants"] += 1
                            save_session_attendees()
                            save_group_sessions()
                            st.success("Joined!")
                            st.rerun()
                    elif already:
                        st.info("Already joined")
        else:
            st.info("No group sessions available.")
        
        # ---------- Messaging ----------
        st.markdown("---")
        st.subheader("📬 Messages")
        counsellors = users[users["role"].str.lower()=="counsellor"]["username"].tolist()
        if counsellors:
            target = st.selectbox("Select Counsellor", counsellors)
            msg = st.text_area("Your message")
            if st.button("Send Reply"):
                if msg.strip():
                    messages.loc[len(messages)] = [target, user["username"], msg, datetime.now(), False]
                    save_msgs()
                    st.success("Sent!")
                    st.rerun()
            st.markdown(f"### Conversation with {target}")
            mark_messages_read(user["username"], target)
            convo = messages[((messages["to"]==user["username"]) & (messages["from"]==target)) |
                             ((messages["from"]==user["username"]) & (messages["to"]==target))].sort_values("date")
            for _, row in convo.iterrows():
                sender = "You" if row["from"]==user["username"] else row["from"]
                st.markdown(f"**{sender} | {row['date'].strftime('%Y-%m-%d %H:%M')}**")
                st.info(row["message"])
        else:
            st.info("No counsellors available.")

    # ---------------- COUNSELLOR DASHBOARD WITH PRIVATE NOTES ----------------
    elif role == "counsellor":
        st.title("🧠 Counsellor Dashboard")
        individuals = users[users["role"].str.lower()=="individual"]["username"].tolist()
        tab1, tab2, tab3, tab4, tab5 = st.tabs(["💬 Chat", "👥 Group Sessions", "📊 Overview", "📈 Insights", "📝 Private Notes"])
        
        # Tab 1: Chat (unchanged)
        with tab1:
            st.subheader("Chat with Individuals")
            col1, col2 = st.columns([1,2])
            with col1:
                for ind in individuals:
                    unread = get_unread_count(ind)
                    label = f"🔴 {ind} ({unread} new)" if unread>0 else f"💬 {ind}"
                    if st.button(label, key=f"chat_{ind}", use_container_width=True):
                        st.session_state.selected_chat_user = ind
                        mark_messages_read(ind, user["username"])
                        st.rerun()
            with col2:
                if st.session_state.selected_chat_user:
                    st.markdown(f"### Chat with {st.session_state.selected_chat_user}")
                    convo = messages[((messages["to"]==st.session_state.selected_chat_user) & (messages["from"]==user["username"])) |
                                     ((messages["from"]==st.session_state.selected_chat_user) & (messages["to"]==user["username"]))].sort_values("date")
                    for _, row in convo.iterrows():
                        if row["from"] == user["username"]:
                            st.markdown(f"**You | {row['date'].strftime('%H:%M')}**")
                            st.info(f"📤 {row['message']}")
                        else:
                            st.markdown(f"**{row['from']} | {row['date'].strftime('%H:%M')}**")
                            st.success(f"📥 {row['message']}")
                    new_msg = st.text_area("Type your message")
                    if st.button("Send"):
                        if new_msg.strip():
                            messages.loc[len(messages)] = [st.session_state.selected_chat_user, user["username"], new_msg, datetime.now(), False]
                            save_msgs()
                            st.rerun()
                else:
                    st.info("Select a user from the left")
        
        # Tab 2: Group Sessions (unchanged)
        with tab2:
            st.subheader("Group Sessions")
            with st.expander("➕ Create New Session"):
                with st.form("create_session"):
                    title = st.text_input("Title")
                    desc = st.text_area("Description")
                    date = st.date_input("Date")
                    time = st.time_input("Time")
                    max_p = st.number_input("Max participants", 5, 50, 10)
                    if st.form_submit_button("Create"):
                        sid = len(group_sessions)+1
                        group_sessions.loc[len(group_sessions)] = [sid, title, desc, user["username"], pd.to_datetime(date), str(time), max_p, 0, "active"]
                        save_group_sessions()
                        st.rerun()
            st.markdown("### Active Sessions")
            active = group_sessions[group_sessions["status"]=="active"]
            for _, s in active.iterrows():
                with st.expander(f"📅 {s['title']} - {s['date'].date()} at {s['time']}"):
                    st.write(s['description'])
                    st.write(f"Participants: {s['current_participants']}/{s['max_participants']}")
                    attendees = session_attendees[session_attendees["session_id"]==s["session_id"]]
                    if not attendees.empty:
                        st.write("Attendees:", ", ".join(attendees["username"].tolist()))
                    if st.button("End Session", key=f"end_{s['session_id']}"):
                        group_sessions.loc[group_sessions["session_id"]==s["session_id"], "status"] = "ended"
                        save_group_sessions()
                        st.rerun()
        
        # Tab 3: Overview (unchanged)
        with tab3:
            st.subheader("High Risk Users")
            if not data.empty:
                high = []
                for name in data["username"].unique():
                    recent = data[data["username"]==name].head(3)
                    if any((recent["stress"]=="High") | (recent["sleep"]<5) | (recent["mood"].isin(["Sad","Stressed"]))):
                        high.append(name)
                if high:
                    st.warning("High risk: " + ", ".join(high))
                else:
                    st.success("No high risk users")
            st.metric("Total Users", len(users))
            st.metric("Total Check-ins", len(data))
            st.metric("Active Group Sessions", len(group_sessions[group_sessions["status"]=="active"]))
        
        # Tab 4: User Insights (unchanged)
        with tab4:
            st.subheader("User Insights")
            sel = st.selectbox("Select User", individuals)
            ud = data[data["username"]==sel]
            if not ud.empty:
                st.line_chart(ud.set_index("date")["stress"].map({"Low":1,"Moderate":2,"High":3}))
                st.write(ud[["date","mood","stress","journal"]].tail(5))
            else:
                st.info("No data for this user")
        
        # Tab 5: Private Notes (NEW FEATURE)
        with tab5:
            st.subheader("📝 Private Counsellor Notes")
            st.caption("These notes are only visible to you. The individual will never see them.")
            selected_individual = st.selectbox("Select Individual", individuals, key="note_user")
            
            # Display existing notes for this individual
            notes = counsellor_notes[(counsellor_notes["counsellor"] == user["username"]) & 
                                     (counsellor_notes["individual"] == selected_individual)].sort_values("date", ascending=False)
            if not notes.empty:
                st.markdown("### Previous Notes")
                for _, note in notes.iterrows():
                    st.markdown(f"**{note['date'].strftime('%Y-%m-%d %H:%M')}**")
                    st.info(note["note"])
                    st.markdown("---")
            else:
                st.info("No notes yet for this individual.")
            
            # Add new note
            with st.form("add_note_form"):
                new_note = st.text_area("Add a private note about this individual")
                if st.form_submit_button("Save Note"):
                    if new_note.strip():
                        counsellor_notes.loc[len(counsellor_notes)] = [user["username"], selected_individual, new_note, datetime.now()]
                        save_counsellor_notes()
                        st.success("Note saved!")
                        st.rerun()

    # ---------------- ADMIN DASHBOARD (unchanged) ----------------
    elif role == "admin":
        st.title("⚙️ Admin Dashboard")
        tabA, tabB, tabC, tabD = st.tabs(["📊 Users", "📈 Analytics", "💬 Messages", "📝 All Counsellor Notes"])
        with tabA:
            st.dataframe(users[["username","role","gender","streak","date_joined"]])
            if st.button("Export Users CSV"):
                st.download_button("Download", users.to_csv(index=False), "users_export.csv")
        with tabB:
            if not data.empty:
                col1, col2 = st.columns(2)
                with col1:
                    st.subheader("Mood Distribution")
                    st.bar_chart(data["mood"].value_counts())
                with col2:
                    st.subheader("Stress Levels")
                    st.bar_chart(data["stress"].value_counts())
            else:
                st.info("No check-in data")
        with tabC:
            st.subheader("Recent Messages")
            st.dataframe(messages.sort_values("date", ascending=False).head(50))
        with tabD:
            st.subheader("All Counsellor Notes")
            if not counsellor_notes.empty:
                st.dataframe(counsellor_notes.sort_values("date", ascending=False))
            else:
                st.info("No notes yet")

# ---------------- FOOTER ----------------
st.markdown("---")
st.caption("💙 StressMap - Your mental wellness companion")