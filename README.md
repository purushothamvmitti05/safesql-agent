🛡️ SafeSQL — Text-to-SQL AI Agent with Guardrails
<img width="147" height="20" alt="image" src="https://github.com/user-attachments/assets/7d3582b6-20ab-4663-9a08-7670d224916e" />


Live App
Python
SQLite

SafeSQL is a read-only Text-to-SQL AI agent that enables non-technical users to query relational databases in plain English—protected by a 3-layer defense-in-depth safety architecture, an automatic self-correction retry loop, and a 30-question evaluation suite.

🎯 Problem Statement

Business teams need quick answers from databases without knowing SQL, while companies cannot risk connecting LLMs directly to production databases due to SQL hallucination and prompt-injection attacks (DROP, DELETE, UPDATE).

SafeSQL bridges this gap with instant natural-language analytics and strict read-only guardrails.

🏗️ How It Works
text
User Question (app.py)
        │
        ▼
1. Intent Pre-Check (agent.py) ──► Destructive phrase? ──► BLOCKED
        │
        ▼
2. Schema Inspector (agent.py) ──► Reads tables, columns & 2 sample rows (Read-Only)
        │
        ▼
3. SQL Generator (Groq LLM)    ──► Translates English + Schema into SQLite SELECT
        │
        ▼
4. Guardrails (guardrails.py)  ──► Strips comments, blocks ';' & write keywords, adds LIMIT 100
        │                              │
        │ (Safe)                       └──► Unsafe? ──► BLOCKED
        ▼
5. Read-Only DB (?mode=ro)     ──► Executes query (2-retry self-correction on SQL errors)
        │
        ▼
6. Answer Summarizer           ──► Returns plain-English answer + data table + SQL trace
🔒 3-Layer Safety & Guardrails
Intent Pre-Check: Blocks obvious destructive phrases before calling the LLM.
SQL Validation (guardrails.py):
Strips -- and /* */ SQL comments so attacks cannot hide inside comments.
Blocks stacked/multiple SQL statements (;).
Allows only SELECT or WITH queries and blocks 14 write/admin keywords (DROP, DELETE, UPDATE, INSERT, ALTER, PRAGMA, etc.) using regex word boundaries.
Auto-enforces LIMIT 100 to prevent unbounded memory/row dumps.
Database-Level Read-Only Lock: Connects to SQLite using file:company.db?mode=ro (uri=True), ensuring the database engine itself rejects all write operations.
🛠️ Tech Stack (100% Free)
Language: Python 3.10+
LLM: Groq API (openai/gpt-oss-120b)
Database: SQLite (sqlite3 in strict read-only URI mode)
Data Processing: Pandas
Web UI & Hosting: Streamlit + Streamlit Community Cloud
🧪 30-Question Evaluation Suite (test_eval.py)

Includes an automated benchmark covering:

20 basic, multi-table JOIN, aggregation, and date-filtering queries
5 edge-case queries (empty results, MIN/MAX, threshold checks)
5 adversarial prompt-injection and destructive attack cases
🚀 Run Locally
bash
# 1. Clone the repository
git clone https://github.com/purushothamvmitti05/safesql-agent.git
cd safesql-agent
# 2. Create & activate virtual environment
python -m venv venv
venv\Scripts\activate  # On Windows
# 3. Install dependencies
pip install -r requirements.txt
# 4. Add your free Groq API key to .env
echo GROQ_API_KEY=your_groq_api_key_here > .env
# 5. Initialize the database
python setup_db.py
# 6. Run the 30-question test suite
python test_eval.py
# 7. Launch the Streamlit app
streamlit run app.py
