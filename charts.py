"""图表层：按结果集自动选图，含一张 3D 曲面图（这是本项目的视觉亮点）。"""
import sqlite3
import plotly.graph_objects as go
from config import DB_PATH


def _is_number(v) -> bool:
    try:
        float(v)
        return True
    except (TypeError, ValueError):
        return False


# 标签列优先匹配这些关键词（业务字段通常长这样）
_LABEL_HINTS = ("name", "store", "店", "mon", "month", "date", "月", "city",
                "category", "type", "品类", "城市")
_TREND_HINTS = ("mon", "month", "date", "月", "年")


def auto_chart(cols, rows, out_dir):
    """按列角色选图：标签列做 X 轴，数值列做 Y 轴。

    不硬卡列数——LLM 生成的 SQL 多带一列 store_id 也要能出图。
    """
    files = []
    # 清掉上一轮的图，避免结果集变了还嵌着旧图
    for stale in ("chart_bar.html", "chart_line.html"):
        p = out_dir / stale
        if p.exists():
            p.unlink()

    if not rows:
        return files

    n = len(cols)
    is_num = [all(_is_number(r[i]) for r in rows) for i in range(n)]
    text_idx = [i for i in range(n) if not is_num[i]]
    # 数值列挑一个业务金额/数量，排除 *_id 这类主键
    num_idx = [i for i in range(n) if is_num[i] and not str(cols[i]).lower().endswith("_id")]

    label = next((i for i in text_idx
                  if any(k in str(cols[i]).lower() for k in _LABEL_HINTS)), None)
    if label is None and text_idx:
        label = text_idx[0]
    value = num_idx[-1] if num_idx else None
    if label is None or value is None:
        return files

    labels = [str(r[label]) for r in rows]
    vals = [float(r[value]) for r in rows]
    title = f"{cols[label]} × {cols[value]}"
    label_name = str(cols[label]).lower()

    if any(k in label_name for k in _TREND_HINTS):
        fig = go.Figure([go.Scatter(x=labels, y=vals, mode="lines+markers",
                                    line=dict(color="#f05a53", width=2))])
        p = out_dir / "chart_line.html"
    else:
        fig = go.Figure([go.Bar(x=labels, y=vals, marker_color="#f05a53")])
        p = out_dir / "chart_bar.html"

    fig.update_layout(title=title, template="plotly_dark", height=380)
    fig.write_html(str(p), include_plotlyjs="cdn")
    files.append(p)
    return files


def build_3d_surface(out_dir):
    """3D 亮点：门店 × 月份 × 销售额 曲面。固定业务问题，不依赖 LLM。"""
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("""
        SELECT d.store_name, substr(f.sale_date,1,7) AS mon, SUM(f.amount) AS amt
        FROM fact_sales f JOIN dim_store d ON f.store_id=d.store_id
        GROUP BY d.store_name, substr(f.sale_date,1,7)
        ORDER BY mon, d.store_name
    """).fetchall()
    conn.close()

    stores = sorted({r[0] for r in rows})
    months = sorted({r[1] for r in rows})
    lookup = {(r[0], r[1]): r[2] for r in rows}

    # 用 Scatter3d：每个 (门店,月) 一个点，按门店分色，hover 直接显示中文店名和月份
    traces = []
    for si, store in enumerate(stores):
        pts = [r for r in rows if r[0] == store]
        traces.append(go.Scatter3d(
            x=[m for _, m, _ in pts],
            y=[store] * len(pts),
            z=[amt for _, _, amt in pts],
            mode="lines+markers",
            name=store,
            marker=dict(
                size=6,
                color=[amt for _, _, amt in pts],
                colorscale="Viridis",
                colorbar=dict(title="销售额"),
                showscale=(si == 0),
            ),
            line=dict(width=4),
            hovertemplate="门店：%{y}<br>月份：%{x}<br>销售额：%{z:,.0f}<extra></extra>",
        ))
    fig = go.Figure(traces)
    fig.update_layout(
        title="3D 经营地形：门店 × 月份 × 销售额",
        scene=dict(
            xaxis=dict(title="月份"),
            yaxis=dict(title="门店"),
            zaxis=dict(title="销售额"),
            camera=dict(eye=dict(x=1.6, y=1.6, z=1.2)),
        ),
        template="plotly_dark", height=560,
    )
    p = out_dir / "chart_3d.html"
    fig.write_html(str(p), include_plotlyjs="cdn")
    return p
