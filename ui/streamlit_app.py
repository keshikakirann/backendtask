import os

import httpx
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.title("FX conversion and audit")

api_key = st.text_input("API key", type="password")
if not api_key:
    st.info("Enter your company's API key to start.")
    st.stop()


def call(method, path, **kwargs):
    try:
        return httpx.request(method, API_URL + path,
                             headers={"X-API-Key": api_key}, timeout=20, **kwargs)
    except httpx.HTTPError:
        st.error("Can't reach the backend. Is it running?")
        st.stop()


me = call("GET", "/me")
if me.status_code != 200:
    st.error("That API key isn't valid.")
    st.stop()
st.success(f"Signed in as {me.json()['company']}")

with st.form("convert"):
    amount = st.text_input("Amount", "100")
    source = st.text_input("From", "USD", max_chars=3)
    target = st.text_input("To", "EUR", max_chars=3)
    on = st.date_input("Date (leave empty for latest)", value=None,
                       min_value="1999-01-04", max_value="today")
    submitted = st.form_submit_button("Convert")

if submitted:
    payload = {"amount": amount, "source": source, "target": target}
    if on:
        payload["date"] = on.isoformat()
    response = call("POST", "/convert", json=payload)
    data = response.json()
    if response.status_code == 200:
        st.metric(f"{data['target']} amount", data["result"])
        st.write(f"Rate {data['rate']} from {data['rate_date']}")
        st.caption(f"Execution ID: {data['execution_id']}")
    else:
        st.error(f"Conversion failed: {data.get('error', response.status_code)}")

st.subheader("Audit history")
history = call("GET", "/audit").json()
if history:
    st.dataframe(history, hide_index=True)
else:
    st.write("No conversions yet.")