import os
import requests
import streamlit as st

BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")

st.set_page_config(page_title="מסך התחלה - תיאום ביקורים", layout="centered")
st.title("מסך התחלה - מערכת תיאום ביקורים")

st.subheader("בדיקת חיבור ל-Backend")
if st.button("בדוק סטטוס שרת"):
    try:
        res = requests.get(f"{BACKEND_URL}/health", timeout=5)
        res.raise_for_status()
        st.success(f"חיבור תקין: {res.json()}")
    except Exception as exc:
        st.error(f"שגיאה בחיבור ל-Backend: {exc}")

st.divider()
st.subheader("בדיקת כתיבה וקריאה מול בסיס הנתונים")

with st.form("visit_test_form"):
    requester_name = st.text_input("שם מבקש / מטופל לבדיקה")
    hospital = st.text_input("בית חולים", value="שיבא")
    submitted = st.form_submit_button("שלח בקשת בדיקה")

if submitted and requester_name.strip():
    try:
        post_res = requests.post(
            f"{BACKEND_URL}/visits",
            json={"requester_name": requester_name.strip(), "hospital": hospital.strip()},
            timeout=5,
        )
        post_res.raise_for_status()
        st.success(f"נשמר בהצלחה: {post_res.json()}")
    except Exception as exc:
        st.error(f"שגיאה בשליחת בקשה: {exc}")

if st.button("טען רשומות קיימות"):
    try:
        get_res = requests.get(f"{BACKEND_URL}/visits", timeout=5)
        get_res.raise_for_status()
        st.json(get_res.json())
    except Exception as exc:
        st.error(f"שגיאה בטעינת רשומות: {exc}")
