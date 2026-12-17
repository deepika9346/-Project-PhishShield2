import re

import streamlit as st

from ai import AIServiceError
from backend import (
    DatabaseError,
    check_message,
    create_chat_session,
    get_chat_messages,
    keyword_search,
)


st.set_page_config(
    page_title="Project PhishShield",
    page_icon="shield",
    layout="centered",
)

st.title("Project PhishShield")
st.caption("Review suspicious messages with clear, practical safety guidance.")
st.warning(
    "Do not enter passwords, one-time codes, payment details, or API keys. "
    "This tool may make mistakes and cannot confirm a link by visiting it."
)


def parse_report(content: str) -> tuple[str, list[str], str] | None:
    sections: dict[str, list[str]] = {
        "risk": [],
        "warnings": [],
        "advice": [],
    }
    active_section = None
    header_pattern = re.compile(
        r"^\s*(?:[-*]\s*)?(Risk(?: level)?|Warning signs?|"
        r"Recommended action|Advice|Action)\s*:\s*(.*?)\s*$",
        re.IGNORECASE,
    )
    other_section_pattern = re.compile(
        r"^\s*(?:Explanation|Sources?|Tool result|Bookmark (?:saved|not saved))\b",
        re.IGNORECASE,
    )

    for line in content.splitlines():
        header = header_pattern.match(line)
        if header:
            label = header.group(1).lower()
            if label.startswith("risk"):
                active_section = "risk"
            elif label.startswith("warning"):
                active_section = "warnings"
            else:
                active_section = "advice"
            if header.group(2):
                sections[active_section].append(header.group(2))
        elif other_section_pattern.match(line):
            active_section = None
        elif active_section and line.strip():
            sections[active_section].append(line.strip())

    risk_match = re.search(
        r"\b(High|Medium|Low)\b",
        " ".join(sections["risk"]),
        re.IGNORECASE,
    )
    advice = "\n".join(sections["advice"]).strip()
    if not risk_match or not advice:
        return None

    warning_signs = []
    for line in sections["warnings"]:
        is_bullet = bool(re.match(r"^\s*(?:[-*]|\d+[.)])\s*", line))
        item = re.sub(r"^\s*(?:[-*]|\d+[.)])\s*", "", line).strip()
        parts = [item]
        if not is_bullet:
            parts = re.split(r"\s*[;,]\s*", item)
        warning_signs.extend(part for part in parts if part)

    return risk_match.group(1).capitalize(), warning_signs, advice


def render_assistant_message(content: str, user_text: str) -> None:
    report = parse_report(content)
    if report:
        risk, warning_signs, advice = report
        with st.container(border=True):
            st.markdown("#### Safety report")
            risk_notice = {
                "High": st.error,
                "Medium": st.warning,
                "Low": st.success,
            }[risk]
            risk_notice(f"Risk level: **{risk}**")

            st.markdown("**Warning signs**")
            if warning_signs:
                for sign in warning_signs:
                    st.badge(sign, color="orange")
            else:
                st.caption("No specific warning signs were listed.")

            st.markdown("**Recommended action**")
            st.write(advice)
        with st.expander("Full AI response"):
            st.text(content)
    else:
        st.text(content)

    sources = keyword_search(user_text)
    if sources:
        st.caption("Retrieved sources")
        for source in sources:
            st.caption(
                f"{source['source']} - {source['title']}"
            )
    else:
        st.caption("No matching internal document sections were found.")


if "phishshield_session_id" not in st.session_state:
    try:
        st.session_state.phishshield_session_id = create_chat_session()
    except DatabaseError as exc:
        st.error(str(exc))
        st.stop()

if st.button("Clear Session", key="clear_session"):
    try:
        st.session_state.phishshield_session_id = create_chat_session()
    except DatabaseError as exc:
        st.error(str(exc))
    else:
        st.session_state.suspicious_text = ""
        st.rerun()

st.subheader("Chat history")
try:
    chat_messages = get_chat_messages(st.session_state.phishshield_session_id)
except DatabaseError as exc:
    st.error(str(exc))
    st.stop()

last_user_text = ""
for message in chat_messages:
    with st.chat_message(message["role"]):
        if message["role"] == "user":
            last_user_text = str(message["content"])
            st.text(last_user_text)
        else:
            render_assistant_message(str(message["content"]), last_user_text)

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
    except AIServiceError as exc:
        st.error(str(exc))
    except DatabaseError as exc:
        st.error(str(exc))
    else:
        st.rerun()
