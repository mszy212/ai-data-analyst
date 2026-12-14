"""LLM 层：自然语言 → SQL，以及结果 → 业务结论。走 OpenAI 兼容接口。"""
import json
import urllib.error
import urllib.request
from config import load_key, BASE_URL, MODEL

SYSTEM_SQL = """你是 SQL 生成器。只输出一条 SQLite SELECT 语句，不要解释、不要 markdown 代码块。
规则：
1. 只能用下面给出的表和字段，不许编造。
2. 日期是文本 YYYY-MM-DD，取年份用 substr(sale_date,1,4)。
3. 金额字段 amount 已是实收总额，不要再乘 quantity。
4. 只 SELECT，不写 INSERT/UPDATE/DELETE。
"""


def _call(messages: list, temperature: float = 0.2) -> str:
    key = load_key()
    if not key:
        raise RuntimeError("未找到 API key")
    body = json.dumps({
        "model": MODEL,
        "messages": messages,
        "temperature": temperature,
    }).encode("utf-8")
    req = urllib.request.Request(
        BASE_URL.rstrip("/") + "/chat/completions",
        data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "ignore")[:300]
        raise RuntimeError(
            f"API 返回 {e.code}｜模型={MODEL}｜地址={BASE_URL}｜响应：{detail}"
        ) from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"网络不通（{BASE_URL}）：{e.reason}") from None
    data = json.loads(raw)
    return data["choices"][0]["message"]["content"]


def text_to_sql(question: str, schema: str) -> str:
    raw = _call([
        {"role": "system", "content": SYSTEM_SQL + "\n表结构：\n" + schema},
        {"role": "user", "content": question},
    ])
    return raw.strip().strip("`").replace("```sql", "").replace("```", "").strip()


def result_to_insight(question: str, sql: str, cols, rows) -> str:
    preview = "\n".join(str(r) for r in rows)
    return _call([
        {"role": "system", "content":
         "你是零售数据分析师。基于查询结果写一段简短业务结论：指出关键数字、"
         "异常点、以及一条可执行建议。不要复述 SQL，不要编造数据里没有的结论。用中文，150 字以内。"},
        {"role": "user", "content":
         f"问题：{question}\nSQL：{sql}\n列名：{cols}\n结果（全部行）：\n{preview}"},
    ], temperature=0.4)
