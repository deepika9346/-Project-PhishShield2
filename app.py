import streamlit as st

from backend import check_message, create_chat_session, get_chat_messages


st.set_page_config(
    page_title="Project PhishShield",
    page_icon="shield",
)

st.title("Project PhishShield")
st.warning(
    "Do not enter passwords, one-time codes, payment details, or API keys. "
    "This tool may make mistakes and cannot confirm a link by visiting it."
)

if "phishshield_session_id" not in st.session_state:
    st.session_state.phishshield_session_id = create_chat_session()

if st.button("Clear Session", key="clear_session"):
    st.session_state.phishshield_session_id = create_chat_session()
    st.session_state.suspicious_text = ""
    st.rerun()

st.subheader("Chat history")
for message in get_chat_messages(st.session_state.phishshield_session_id):
    with st.chat_message(message["role"]):
        st.text(message["content"])

with st.form("check_suspicious_text", clear_on_submit=True):
    suspicious_text = st.text_area(
        "Suspicious message or text",
        placeholder="Paste the suspicious email, text, or message here...",
        key="suspicious_text",
    )
    submitted = st.form_submit_button("Check", type="primary")

if submitted:
    try:
        check_message(
            suspicious_text,
            session_id=st.session_state.phishshield_session_id,
        )
    except ValueError as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error(f"Unable to complete the check: {exc}")
    else:
        st.rerun()
