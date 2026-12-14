"""AI 数据分析助手：自然语言提问 → SQL → 数据 → 结论 → 3D 报告。

用法：
    python main.py "哪家店销售额最高"
    python main.py --demo          # 不调 API，用预置 SQL 演示全链路
"""
import sys
import html
from pathlib import Path

from config import OUT_DIR, load_key
from db import schema_text, run_sql
from charts import auto_chart, build_3d_surface

DEFAULT_Q = "统计每家门店的总销售额，按销售额降序"
DEMO_SQL = ("SELECT d.store_name, ROUND(SUM(f.amount),2) AS total_amount "
            "FROM fact_sales f JOIN dim_store d ON f.store_id=d.store_id "
            "GROUP BY d.store_name ORDER BY total_amount DESC")


def build_report(question, sql, cols, rows, insight, chart_files, report_path):
    """拼一个独立 HTML 报告，图表用 iframe 嵌入。"""
    head = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI 数据分析报告</title><style>
body{font-family:"Microsoft YaHei",sans-serif;background:#101113;color:#f3f0eb;margin:0;padding:32px;line-height:1.7}
h1{font-size:26px} .q{color:#f05a53;font-size:18px;margin:18px 0}
pre{background:#1a1c1f;padding:14px;border-radius:6px;overflow:auto;color:#9fe8d0}
table{border-collapse:collapse;width:100%;margin:16px 0}th,td{border:1px solid #333;padding:8px;text-align:left}
th{background:#1a1c1f}.insight{background:#1a1c1f;border-left:3px solid #f05a53;padding:14px;margin:18px 0}
iframe{width:100%;border:0;background:#111;border-radius:6px;margin:12px 0}.note{color:#888;font-size:13px}
</style></head><body>"""
    tbl = ["<table><tr>" + "".join(f"<th>{html.escape(str(c))}</th>" for c in cols) + "</tr>"]
    for r in rows[:30]:
        tbl.append("<tr>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in r) + "</tr>")
    tbl.append("</table>")
    frames = "".join(
        f'<iframe src="{p.name}" height="420" loading="lazy"></iframe>' for p in chart_files
    )
    body = (
        "<h1>AI 数据分析报告</h1>"
        f'<div class="note">自动生成 · 数据源 retail.db（43,883 行销售明细）</div>'
        f'<div class="q">问题：{html.escape(question)}</div>'
        "<h3>生成的 SQL</h3><pre>" + html.escape(sql) + "</pre>"
        "<h3>查询结果</h3>" + "".join(tbl) +
        "<h3>业务结论</h3><div class=\"insight\">" + html.escape(insight) + "</div>"
        "<h3>可视化</h3>" + frames
    )
    report_path.write_text(head + body + "</body></html>", encoding="utf-8")
    return report_path


def main():
    args = sys.argv[1:]
    demo = "--demo" in args
    args = [a for a in args if a != "--demo"]
    question = args[0] if args else DEFAULT_Q

    OUT_DIR.mkdir(exist_ok=True)
    schema = schema_text()

    if demo or not load_key():
        print("[模式] DEMO（不调 API）")
        sql = DEMO_SQL
        insight = ("五马街店以 18,267,148.68 居首，四家店总额集中在 1795~1827 万区间，"
                   "差距仅 1.75%。建议把分析重点放在品类结构而非门店差异。")
    else:
        print("[模式] LIVE（调用 LLM 生成 SQL）")
        from llm import text_to_sql, result_to_insight
        sql = text_to_sql(question, schema)
        print("[SQL]", sql)

    cols, rows = run_sql(sql)
    print(f"[结果] {len(rows)} 行 × {len(cols)} 列")

    if not demo and load_key():
        from llm import result_to_insight
        try:
            insight = result_to_insight(question, sql, cols, rows)
        except Exception as e:
            insight = f"（LLM 结论生成失败：{e}）"

    charts = auto_chart(cols, rows, OUT_DIR)
    charts.append(build_3d_surface(OUT_DIR))
    report = build_report(question, sql, cols, rows, insight, charts, OUT_DIR / "report.html")
    print("[报告]", report)


if __name__ == "__main__":
    main()
