import streamlit as st
import streamlit_authenticator as stauth
import sqlite3
import pandas as pd

# ==========================================
# 1. DATABASE SETUP
# ==========================================
def init_db():
    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            name TEXT,
            password TEXT
        )
    """)
    conn.commit()
    conn.close()

def get_all_users():
    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute("SELECT username, name, password FROM users")
    rows = c.fetchall()
    conn.close()
    
    credentials = {"usernames": {}}
    for row in rows:
        credentials["usernames"][row[0]] = {
            "name": row[1],
            "password": row[2]
        }
    return credentials

def add_user(username, name, plaintext_password):
    hashed_password = stauth.Hasher.hash(plaintext_password)
    try:
        conn = sqlite3.connect("users.db")
        c = conn.cursor()
        c.execute("INSERT INTO users VALUES (?, ?, ?)", (username, name, hashed_password))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False

# Database initial setup
init_db()
credentials = get_all_users()

# ==========================================
# 2. AUTHENTICATION UI
# ==========================================
st.set_page_config(page_title="EcoAir Analytics Portal", page_icon="🌱", layout="centered")

authenticator = stauth.Authenticate(
    credentials=credentials,
    cookie_name="aqi_app_cookie",
    key="signature_key_12345",
    cookie_expiry_days=30
)

# Render login widget
authenticator.login(location='main')

# Sign-up framework if login fails
if st.session_state.get("authentication_status") is False:
    st.error('Username or password incorrect. Please try again.')
    st.markdown("---")
    st.subheader("🆕 New User? Register Here")
    new_user = st.text_input("Choose a Username")
    new_name = st.text_input("Your Full Name")
    new_pass = st.text_input("Choose a Password", type="password")
    if st.button("Register Account"):
        if new_user and new_name and new_pass:
            if add_user(new_user, new_name, new_pass):
                st.success("Registration successful! Please refresh your browser page and log in.")
            else:
                st.error("Username already exists.")
        else:
            st.warning("Please fill out all registration fields.")

# Sign-up framework if no active session
elif st.session_state.get("authentication_status") is None:
    st.warning('Please enter your username and password to access the project.')
    st.markdown("---")
    st.subheader("🆕 New User? Register Here")
    new_user = st.text_input("Choose a Username", key="reg_un")
    new_name = st.text_input("Your Full Name", key="reg_name")
    new_pass = st.text_input("Choose a Password", type="password", key="reg_pwd")
    if st.button("Register Account", key="reg_btn"):
        if new_user and new_name and new_pass:
            if add_user(new_user, new_name, new_pass):
                st.success("Registration successful! You can now scroll up to log in.")
            else:
                st.error("Username already exists.")
        else:
            st.warning("Please fill out all registration fields.")

# ==========================================
# 3. AQI DASHBOARD ENGINE (WHEN LOGGED IN)
# ==========================================
if st.session_state.get("authentication_status"):
    # Sidebar logout configuration
    authenticator.logout(button_name='Logout', location='sidebar')
    current_name = st.session_state.get("name", "User")
    st.sidebar.title(f"👤 Welcome, {current_name}!")
    st.sidebar.markdown("This portal computes real-time ambient air quality metrics based on data validation parameters.")

    st.title("🌱 Real-Time Air Quality Index Predictor")
    st.write("Enter the concentration metrics of ambient air pollutants below to analyze the health safety threshold.")

    st.subheader("📥 Enter Pollutant Concentrations (µg/m³)")
    
    col1, col2 = st.columns(2)
    with col1:
        pm25 = st.number_input("PM2.5 (Fine Particulate Matter)", min_value=0.0, max_value=500.0, value=35.0, step=1.0)
        pm10 = st.number_input("PM10 (Coarse Particulate Matter)", min_value=0.0, max_value=600.0, value=75.0, step=1.0)
    with col2:
        no2 = st.number_input("NO2 (Nitrogen Dioxide)", min_value=0.0, max_value=400.0, value=20.0, step=1.0)
        so2 = st.number_input("SO2 (Sulfur Dioxide)", min_value=0.0, max_value=1600.0, value=15.0, step=1.0)

    if st.button("Analyze Air Quality Index", type="primary"):
        # standard Indian sub-index estimation logic
        calculated_aqi = max(pm25 * 1.2, pm10 * 0.9, no2 * 1.1, so2 * 1.5)
        aqi_score = min(int(calculated_aqi), 500)

        if aqi_score <= 50:
            status, color, alert = "Good", "🟢", "Air quality is satisfactory; minimal risk present."
        elif aqi_score <= 100:
            status, color, alert = "Satisfactory", "🟡", "Minor breathing discomfort for sensitive individuals."
        elif aqi_score <= 200:
            status, color, alert = "Moderate", "🟠", "May cause breathing discomfort to people with lungs, asthma, and heart diseases."
        elif aqi_score <= 300:
            status, color, alert = "Poor", "🔴", "May cause breathing discomfort to most people on prolonged exposure."
        else:
            status, color, alert = "Severe", "💀", "Affects healthy people and seriously impacts those with existing diseases."

        st.markdown("---")
        st.subheader("📊 Output Analysis Dashboard")
        
        metric_col1, metric_col2 = st.columns(2)
        with metric_col1:
            st.metric(label="Estimated AQI Score", value=aqi_score)
        with metric_col2:
            st.markdown(f"### Health Classification: {color} **{status}**")            
        st.info(f"**Health Advisory Notice:** {alert}")

        st.markdown("### 📋 Input Profile Summary")
        summary_df = pd.DataFrame({
            "Pollutant": ["PM2.5", "PM10", "NO2", "SO2"],
            "Input Value (µg/m³)": [pm25, pm10, no2, so2],
            "Threshold Limit": [60, 100, 80, 80]
        })
        st.table(summary_df)