"""数据库层：读 schema、执行 LLM 生成的 SQL、安全校验。"""
import sqlite3
from config import DB_PATH


def schema_text() -> str:
    """把真实表结构吐成给 LLM 看的文本，避免 LLM 瞎编字段。"""
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT name, sql FROM sqlite_master WHERE type='table' "
        "AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    conn.close()
    parts = []
    for name, sql in rows:
        parts.append(f"表 {name}:\n{sql}")
    return "\n\n".join(parts)


def safe_sql(sql: str) -> bool:
    """只允许 SELECT / WITH，挡住删库改表。"""
    s = sql.strip().lstrip("\ufeff ").lower()
    if not (s.startswith("select") or s.startswith("with")):
        return False
    banned = ("insert", "update", "delete", "drop", "alter", "create", "attach", "pragma")
    return not any(b in s.split() for b in banned)


def run_sql(sql: str):
    """执行 SQL，返回 (columns, rows)。出错抛异常交给上层。"""
    if not safe_sql(sql):
        raise ValueError("拒绝执行非只读 SQL")
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        return cols, rows
    finally:
        conn.close()
