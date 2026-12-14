# AI 数据分析助手（ai-data-analyst）

自然语言提问 → LLM 生成 SQL → 本地执行 → 业务结论 → **3D 经营地形图** → HTML 报告。

一个项目同时覆盖两个简历亮点：**AI Agent 工程** + **3D 数据可视化**。不是把 3D 当装饰，而是用 3D 曲面回答"哪家店哪个月卖得最好"这个真实业务问题。

## 业务问题

零售老板想知道：四家店在 24 个月里，销售额的"地形"长什么样——哪家店在哪个季节能站上高点，哪些月份集体塌陷。二维表看不出这种三维关系，所以用 3D 曲面。

## 数据

`data/retail.db`：SQLite，43,883 行销售事实 + 4 家门店维表，2025-01 ~ 2026-12。来自同系列 `wenzhou-shoe-project` 达梦数仓项目的仿真数据。

| 表 | 行 | 关键字段 |
|---|---:|---|
| fact_sales | 43883 | sale_date / store_id / sku_id / quantity / amount |
| dim_store | 4 | store_id / store_name |

## 处理链路

```
用户问题（中文）
   ↓  llm.text_to_sql()      # 带真实 schema，防 LLM 编字段
SQL 语句
   ↓  db.safe_sql()           # 只读校验：只放行 SELECT/WITH，挡住删库
查询结果
   ↓  llm.result_to_insight() # 只基于结果写结论，不编造
结论 + 图表 + 报告
   ↓  charts.build_3d_surface()
output/report.html
```

**关键工程设计**（面试可讲）：

1. **schema 注入**：把 `sqlite_master` 里的真实 DDL 喂给 LLM，而不是靠提示词描述表结构——LLM 编造字段的概率直接压到接近 0。
2. **SQL 安全闸**：`safe_sql()` 只放行 `SELECT` / `WITH`，检测到 `INSERT/UPDATE/DELETE/DROP/PRAGMA/ATTACH` 直接拒绝。**LLM 生成的 SQL 绝不能直接执行**——这是 Agent 落地最基本的安全设计。
3. **双模式降级**：没配 API key 时自动切 DEMO 模式，用预置 SQL 跑通全链路。演示不依赖网络和额度。
4. **结论约束**：给 LLM 的 system prompt 明确"不要编造数据里没有的结论"，并把结果集全量喂进去（早期只喂前 20 行，导致尾部极值漏判，已修复，详见踩坑手册）。

## 3D 可视化

`charts.build_3d_surface()` 用 Plotly `Scatter3d`，每条线是一家店的 24 个月走势：

- X 轴 = 24 个月，Y 轴 = 4 家门店，Z 轴 = 月销售额
- 一张图直接看出：2025-07 大促是全行业尖峰、2026-09 集体塌陷
- 这是"3D 有业务意义"的关键——不是把柱状图拉成 3D 好看

**踩过的坑**：最初用 `go.Surface` 做曲面，但 Surface 的 y 轴只能吃索引，`ticktext` 里的中文店名在部分 Plotly 版本下丢失，图上看不出是哪个店。改成 `Scatter3d` 按门店分色 + `name=店名`，hover 直接显示中文，问题解决。

## 运行

```bash
# 唯一依赖是 plotly：取数用标准库 sqlite3，调 LLM 用标准库 urllib（不引入 pandas / openai）
python -m pip install --target .deps -i https://pypi.org/simple plotly

# 设置 PYTHONPATH 后运行（Windows PowerShell）
$env:PYTHONPATH = ".deps"
python main.py --demo                          # 不调 API，跑通全链路
python main.py "2026年各月的销售额趋势"          # 调 LLM 真生成 SQL
```

API key 从 `AI_ANALYST_KEY_FILE`（默认指向本机 `API-KEY/gpt-dsh.txt`）第 9 行读取，并按行内第一个 `sk-` token 截取——原文件每行都带中文备注，直接整行塞进 HTTP header 会因非 ASCII 字符报错。**key 不写进代码、不传 GitHub**，换机器只需改环境变量。

## 产出

`output/report.html`：单文件报告，含生成的 SQL、结果表、业务结论、自动图表 + 3D 图。可直接发给老板/贴进作品集。

## 简历写法（STAR）

> **背景**：门店月度经营分析靠人工拉表，二维报表看不出门店×时间的销售结构。
> **动作**：搭建自然语言驱动的 AI 分析助手，LLM 基于真实 schema 生成 SQL，加只读安全校验后本地执行；用 Plotly 3D 曲面呈现门店×月份×销售额三维关系，自动生成 HTML 报告。
> **结果**：一句话提问即可出报告，覆盖 43,883 行明细；3D 曲面直观暴露 2025-07 大促尖峰与 2026-09 集体回落。
