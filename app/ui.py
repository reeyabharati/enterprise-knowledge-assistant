import streamlit as st
from dotenv import load_dotenv

from app.generate import answer_question

load_dotenv()

st.set_page_config(page_title="Enterprise Knowledge Assistant")
st.title("Enterprise Knowledge Assistant")
st.caption(
    "Ask questions about the NIST Cybersecurity Framework 2.0, the NIST AI Risk Management "
    "Framework, the NIST Generative AI Profile and a sample employee handbook. "
    "Answers cite the source file and page, and the assistant says so when it can't find an answer."
)

with st.form("ask"):
    question = st.text_input(
        "Your question",
        placeholder="e.g. What are the six functions of the NIST Cybersecurity Framework 2.0?",
    )
    submitted = st.form_submit_button("Ask")

if submitted and question.strip():
    with st.spinner("Searching the documents..."):
        try:
            result = answer_question(question.strip())
        except Exception:
            st.error("Something went wrong while generating the answer. Please try again in a moment.")
            st.stop()

    st.subheader("Answer")
    st.write(result["answer"])

    if result["sources"]:
        st.subheader("Sources")
        for s in result["sources"]:
            st.write(f"[{s['n']}] {s['source']}, page {s['page']}")