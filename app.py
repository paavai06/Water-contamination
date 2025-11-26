import streamlit as st
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import smtplib
from email.mime.text import MIMEText
import mqtt_reader

# ✅ Start MQTT background thread
mqtt_reader.start_mqtt()

st.set_page_config(page_title="Water Contamination Predictor", layout="centered")
st.title("Water Contamination Predictor")

# ✅ Gmail alert setup
SENDER_EMAIL = "aprilbhoo10@gmail.com"       # 🔹 Replace with your Gmail
APP_PASSWORD = "fkgt mpoi olsc gjlc"    # 🔹 Replace with your Gmail app password
RECEIVER_EMAIL = "aprilbhoo10@gmail.com"     # 🔹 You can keep same as sender

def send_email_alert(tds, turbidity, status):
    subject = "⚠️ Water Contamination Alert – Heavily Polluted Water Detected!"
    body = f"""
    Alert from Water Contamination Predictor 🚨

    Status: {status}
    TDS: {tds:.2f} ppm
    Turbidity: {turbidity:.2f} NTU

    Immediate action recommended!
    """

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = SENDER_EMAIL
    msg["To"] = RECEIVER_EMAIL

    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(SENDER_EMAIL, APP_PASSWORD)
            server.send_message(msg)
        print("✅ Email alert sent successfully!")
    except Exception as e:
        print("❌ Email failed:", e)


# ✅ Generate synthetic dataset (no change)
@st.cache_data
def generate_data(seed=42, n=200):
    np.random.seed(seed)
    tds = np.concatenate([
        np.random.normal(250, 80, n),
        np.random.normal(650, 120, n),
        np.random.normal(1100, 150, n)
    ])
    turb = np.concatenate([
        np.random.normal(3, 2, n),
        np.random.normal(12, 4, n),
        np.random.normal(25, 6, n)
    ])
    labels = (['Clean']*n) + (['Slightly_Polluted']*n) + (['Heavily_Polluted']*n)
    return pd.DataFrame({'TDS': tds, 'Turbidity': turb, 'Contamination': labels})


# ✅ Train model (no change)
@st.cache_resource
def train_model(df):
    X = df[['TDS', 'Turbidity']]
    y = df['Contamination']
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42)
    clf = RandomForestClassifier(
        n_estimators=15,
        max_depth=5,
        min_samples_leaf=10,
        max_features='sqrt',
        random_state=42
    )
    clf.fit(X_train, y_train)
    y_pred = clf.predict(X_test)
    report = classification_report(y_test, y_pred, output_dict=True)
    accuracy = clf.score(X_test, y_test)
    return clf, X, X_test, y_test, report, accuracy


# ✅ Run model
df = generate_data()
clf, X, X_test, y_test, report, accuracy = train_model(df)

# ✅ Model performance (no change)
st.header("Model Performance")
st.subheader("Classification Report")
report_df = pd.DataFrame(report).transpose()
st.dataframe(report_df.style.format({"precision": "{:.2f}"}))
st.write(f"Model Accuracy: {accuracy*100:.2f}%")

st.info("""
Water Quality Thresholds:

TDS (Total Dissolved Solids):
- Clean: < 300 ppm
- Acceptable: 300-600 ppm
- Slightly Polluted: 600-900 ppm
- Hazardous: > 900 ppm

Turbidity:
- Clean: < 5 NTU
- Acceptable: 5-10 NTU
- Slightly Polluted: 10-20 NTU
- Hazardous: > 20 NTU
""")

# ✅ Forecast simulation (no change except email alert inside)
st.header("Contamination Forecast Simulation")
tds_start = st.number_input("Starting TDS (ppm)", value=500.0)
turb_start = st.number_input("Starting Turbidity (NTU)", value=5.0)
steps = st.slider("Days to simulate", min_value=1, max_value=30, value=10)

def simulate(clf, start_tds, start_turb, steps):
    rows = []
    tds_val = start_tds
    turb_val = start_turb
    for day in range(steps):
        tds_val += np.random.randint(50, 80)
        turb_val += np.random.uniform(1, 2.5)
        pred = clf.predict(pd.DataFrame([[tds_val, turb_val]], columns=X.columns))[0]
        rows.append({'Day': day+1, 'TDS': round(tds_val, 1), 'Turbidity': round(turb_val, 2), 'Prediction': pred})
        # 🔹 Send email if heavily polluted
        if pred == "Heavily_Polluted":
            send_email_alert(tds_val, turb_val, pred)
    return pd.DataFrame(rows)

if st.button("Run Simulation"):
    sim_df = simulate(clf, tds_start, turb_start, steps)
    st.table(sim_df)

st.markdown("---")

# ✅ Live MQTT data section
st.header("Live Prediction from Adafruit IO (MQTT)")
if st.button("Fetch latest MQTT reading"):
    latest = mqtt_reader.get_latest()
    if not latest:
        st.info("No MQTT reading available yet.")
    else:
        tds = latest["tds"]
        turbidity = latest["turbidity"]
        st.write(f"TDS: {tds}, Turbidity: {turbidity}")
        df_new = pd.DataFrame([[tds, turbidity]], columns=X.columns)
        pred = clf.predict(df_new)[0]
        st.write("Prediction:", pred)
        st.json(latest)

        # 🔹 Send Gmail alert if "Heavily_Polluted"
        if pred == "Heavily_Polluted":
            send_email_alert(tds, turbidity, pred)



