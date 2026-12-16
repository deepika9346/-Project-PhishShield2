import streamlit as st

from backend import check_message


st.set_page_config(
    page_title="Project PhishShield",
    page_icon="shield",
)

st.title("Project PhishShield")
st.warning(
    "Do not enter passwords, one-time codes, payment details, or API keys. "
    "This tool may make mistakes and cannot confirm a link by visiting it."
)

suspicious_text = st.text_area(
    "Suspicious message or text",
    placeholder="Paste the suspicious email, text, or message here...",
)

if st.button("Check", type="primary"):
    try:
        result = check_message(suspicious_text)
    except ValueError as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error(f"Unable to complete the check: {exc}")
    else:
        st.subheader("Safety report")
        st.write(result)
