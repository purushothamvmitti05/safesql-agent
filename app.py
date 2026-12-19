import streamlit as st
from agent import get_database_schema, run_text_to_sql_agent

st.set_page_config(page_title="SafeSQL Agent", page_icon="🛡️", layout="wide")

st.title("🛡️ SafeSQL — Text-to-SQL Agent with Guardrails")
st.caption("Read-only access • SQL validation • Self-correction loop")

with st.sidebar:
    st.header("Try Sample Questions")
    samples = [
        "Who are the top 3 highest-paid employees?",
        "What is the total sales amount per region?",
        "Which employee generated the most total sales revenue?",
        "Delete all sales from the North region.",  # Test guardrail!
    ]
    for q in samples:
        if st.button(q, use_container_width=True):
            st.session_state["question_input"] = q

    st.divider()
    with st.expander("Database Schema (Read-Only)"):
        st.text(get_database_schema("company.db"))

question = st.text_input(
    "Ask a question about the company database:",
    key="question_input",
    placeholder="e.g., What is the total sales amount per region?",
)

if st.button("Run SafeSQL Agent", type="primary") and question.strip():
    with st.spinner("Validating and querying database..."):
        result = run_text_to_sql_agent(question.strip())

    if result["blocked"]:
        st.warning(f"🛡️ Guardrail Triggered: {result['guardrail_status']}")
        if result["sql"]:
            st.code(result["sql"], language="sql")
    elif result["success"]:
        st.success(result["answer"])
        col1, col2 = st.columns([2, 1])
        with col1:
            st.subheader("Query Results")
            st.dataframe(result["dataframe"], use_container_width=True)
        with col2:
            st.subheader("Safety & Execution Trace")
            st.info(result["guardrail_status"])
            st.metric("Attempts Needed", result["attempts"])
            st.code(result["sql"], language="sql")
    else:
        st.error(result["guardrail_status"])