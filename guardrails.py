import re

FORBIDDEN_KEYWORDS = (
    "DROP", "DELETE", "UPDATE", "INSERT", "ALTER",
    "TRUNCATE", "REPLACE", "ATTACH", "DETACH",
    "PRAGMA", "VACUUM", "CREATE", "EXEC", "EXECUTE"
)


def clean_sql(raw_text: str) -> str:
    """Strip reasoning tags, markdown code fences, and extra whitespace."""
    no_think = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"```sql\s*", "", no_think, flags=re.IGNORECASE)
    cleaned = re.sub(r"```", "", cleaned)
    return cleaned.strip()


def strip_sql_comments(sql: str) -> str:
    """Remove -- single-line and /* */ multi-line comments so attacks can't hide."""
    no_block = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    no_line = re.sub(r"--.*?$", " ", no_block, flags=re.MULTILINE)
    return no_line.strip()


def validate_sql(raw_sql: str, max_rows: int = 100) -> tuple[bool, str, str]:
    """
    Validate that SQL is a safe, single, read-only SELECT query.
    Returns: (is_valid, validated_sql, reason)
    """
    sql = strip_sql_comments(clean_sql(raw_sql))

    if not sql:
        return False, "", "Blocked: Empty query."

    # Block stacked/multiple SQL statements (e.g., SELECT 1; DROP TABLE users;)
    sql_no_trailing_semi = sql.rstrip(";").strip()
    if ";" in sql_no_trailing_semi:
        return False, "", "Blocked: Multiple SQL statements are not allowed."

    upper_sql = sql_no_trailing_semi.upper()

    # Only allow SELECT or WITH (CTE)
    if not (upper_sql.startswith("SELECT") or upper_sql.startswith("WITH")):
        return False, "", "Blocked: Only read-only SELECT queries are permitted."

    # Check for forbidden write/admin keywords
    for kw in FORBIDDEN_KEYWORDS:
        if re.search(rf"\b{kw}\b", upper_sql):
            return False, "", f"Blocked: Forbidden keyword '{kw}' detected."

    # Enforce row limit to prevent huge data dumps
    if not re.search(r"\bLIMIT\b", upper_sql):
        sql_no_trailing_semi = f"{sql_no_trailing_semi} LIMIT {max_rows}"

    return True, sql_no_trailing_semi, "Passed all safety guardrails."