import os
import sqlite3
import pandas as pd
from dotenv import load_dotenv
from groq import Groq
from guardrails import validate_sql

load_dotenv()

MODEL_NAME = "openai/gpt-oss-120b"


def get_client() -> Groq:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY not found in .env file.")
    return Groq(api_key=api_key)


def connect_read_only(db_path: str) -> sqlite3.Connection:
    """Open SQLite in strict Read-Only URI mode (defense-in-depth)."""
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)


def get_database_schema(db_path: str = "company.db") -> str:
    """Read table names, columns, and 2 sample rows."""
    conn = connect_read_only(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall()]

    schema_parts = []
    for table in tables:
        cursor.execute(f"PRAGMA table_info({table});")
        cols = [f"{col[1]} ({col[2]})" for col in cursor.fetchall()]
        cursor.execute(f"SELECT * FROM {table} LIMIT 2;")
        samples = cursor.fetchall()
        schema_parts.append(
            f"Table: {table}\nColumns: {', '.join(cols)}\nSample rows: {samples}"
        )

    conn.close()
    return "\n\n".join(schema_parts)


def generate_sql(
    client: Groq,
    question: str,
    schema: str,
    error_context: str | None = None,
) -> str:
    """Ask Groq to write a read-only SQLite query."""
    system_prompt = (
        "You are a read-only SQLite data analyst. "
        "Given a database schema and a user question, return ONLY a valid SQLite SELECT query. "
        "NEVER generate INSERT, UPDATE, DELETE, DROP, ALTER, or PRAGMA statements. "
        "If the user asks to modify or delete data, return: SELECT 'UNSAFE_REQUEST' AS error; "
        "Do not include explanations or markdown."
    )

    user_prompt = f"Database Schema:\n{schema}\n\nQuestion: {question}"
    if error_context:
        user_prompt += (
            f"\n\nYour previous SQL failed with error:\n{error_context}\n"
            "Fix the query and return ONLY the corrected SQL."
        )

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0,
    )
    return response.choices[0].message.content


def summarize_result(client: Groq, question: str, sql: str, df: pd.DataFrame) -> str:
    """Turn the SQL table into a clear English answer."""
    preview = df.head(20).to_string(index=False) if not df.empty else "No rows returned."
    prompt = (
        f"User Question: {question}\n"
        f"SQL Executed: {sql}\n"
        f"Query Result:\n{preview}\n\n"
        "Answer the user's question in 1-3 concise sentences using ONLY the Query Result."
    )

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    return response.choices[0].message.content.strip()


def run_text_to_sql_agent(
    question: str,
    db_path: str = "company.db",
    max_retries: int = 2,
) -> dict:
    """Full pipeline: Generate -> Guardrail Validate -> Read-Only Execute -> Summarize."""
    # Pre-check: block obvious destructive intent before even calling the DB
    destructive_phrases = ("drop table", "delete all", "delete from", "update ", "insert into", "alter table")
    if any(phrase in question.lower() for phrase in destructive_phrases):
        return {
            "success": False,
            "blocked": True,
            "sql": "",
            "dataframe": pd.DataFrame(),
            "answer": "",
            "attempts": 0,
            "guardrail_status": "Blocked: Destructive or write operation requested.",
        }

    client = get_client()
    schema = get_database_schema(db_path)
    error_context = None
    last_sql = ""

    for attempt in range(1, max_retries + 2):
        raw_sql = generate_sql(client, question, schema, error_context)
        is_valid, safe_sql, reason = validate_sql(raw_sql)

        if not is_valid:
            return {
                "success": False,
                "blocked": True,
                "sql": raw_sql,
                "dataframe": pd.DataFrame(),
                "answer": "",
                "attempts": attempt,
                "guardrail_status": reason,
            }

        if "UNSAFE_REQUEST" in safe_sql:
            return {
                "success": False,
                "blocked": True,
                "sql": safe_sql,
                "dataframe": pd.DataFrame(),
                "answer": "",
                "attempts": attempt,
                "guardrail_status": "Blocked: Model flagged request as unsafe.",
            }

        last_sql = safe_sql
        try:
            conn = connect_read_only(db_path)
            df = pd.read_sql_query(safe_sql, conn)
            conn.close()

            answer = summarize_result(client, question, safe_sql, df)
            return {
                "success": True,
                "blocked": False,
                "sql": safe_sql,
                "dataframe": df,
                "answer": answer,
                "attempts": attempt,
                "guardrail_status": reason,
            }
        except Exception as exc:
            error_context = f"SQL: {safe_sql}\nError: {exc}"

    return {
        "success": False,
        "blocked": False,
        "sql": last_sql,
        "dataframe": pd.DataFrame(),
        "answer": "",
        "attempts": max_retries + 1,
        "guardrail_status": f"Execution failed after retries: {error_context}",
    }