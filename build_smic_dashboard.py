from __future__ import annotations

import datetime as dt
import json
import os
import urllib.error
import urllib.request
from pathlib import Path


TOKEN = os.environ.get("TUSHARE_TOKEN")
TS_CODE = "688981.SH"
COMPANY_NAME = "中芯国际"

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
OUTPUT_HTML = ROOT / "smic_dashboard.html"
OUTPUT_JSON = DATA_DIR / "smic_1y_daily.json"


def fetch_daily_bars() -> list[dict]:
    if not TOKEN:
        raise RuntimeError("Please set the TUSHARE_TOKEN environment variable before fetching data.")

    end_date = dt.date.today()
    start_date = end_date - dt.timedelta(days=365)
    payload = {
        "api_name": "daily",
        "token": TOKEN,
        "params": {
            "ts_code": TS_CODE,
            "start_date": start_date.strftime("%Y%m%d"),
            "end_date": end_date.strftime("%Y%m%d"),
        },
        "fields": "ts_code,trade_date,open,high,low,close,vol,amount",
    }

    request = urllib.request.Request(
        "https://api.tushare.pro/",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = response.read().decode("utf-8")
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Failed to fetch Tushare data: {exc}") from exc

    result = json.loads(body)
    if result.get("code") != 0:
        raise RuntimeError(f"Tushare API error: {result}")

    data = result.get("data", {})
    fields = data.get("fields", [])
    items = data.get("items", [])
    rows = [dict(zip(fields, item)) for item in items]
    rows.sort(key=lambda row: row["trade_date"])
    return rows


def render_html(rows: list[dict]) -> str:
    close_values = [row["close"] for row in rows]
    min_close = min(close_values) if close_values else 0
    max_close = max(close_values) if close_values else 0
    first_date = rows[0]["trade_date"] if rows else ""
    last_date = rows[-1]["trade_date"] if rows else ""
    embedded_data = json.dumps(rows, ensure_ascii=False)

    template = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>__COMPANY_NAME__ 近一年交易面板</title>
  <script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"></script>
  <style>
    :root {
      --bg: #08111f;
      --panel: rgba(10, 20, 34, 0.88);
      --panel-border: rgba(148, 163, 184, 0.18);
      --text: #e5eefc;
      --muted: #8ea1c3;
      --accent: #36d399;
      --accent-2: #60a5fa;
      --down: #f87171;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      font-family: "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
      color: var(--text);
      background:
        radial-gradient(circle at top left, rgba(96, 165, 250, 0.18), transparent 35%),
        radial-gradient(circle at top right, rgba(54, 211, 153, 0.16), transparent 28%),
        linear-gradient(180deg, #07111f 0%, #0b1526 55%, #050914 100%);
    }
    .shell {
      max-width: 1400px;
      margin: 0 auto;
      padding: 28px 20px 36px;
    }
    .hero {
      display: grid;
      gap: 16px;
      grid-template-columns: 1.4fr 0.6fr;
      align-items: end;
      margin-bottom: 18px;
    }
    .title {
      font-size: clamp(28px, 4vw, 46px);
      margin: 0;
      letter-spacing: 0.04em;
    }
    .subtitle {
      margin: 10px 0 0;
      color: var(--muted);
      line-height: 1.6;
    }
    .stats {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
    }
    .card {
      padding: 14px 16px;
      border: 1px solid var(--panel-border);
      border-radius: 16px;
      background: linear-gradient(180deg, rgba(15, 23, 42, 0.82), rgba(7, 13, 26, 0.92));
      box-shadow: 0 18px 48px rgba(2, 6, 23, 0.35);
      backdrop-filter: blur(14px);
    }
    .card .label {
      color: var(--muted);
      font-size: 12px;
      margin-bottom: 6px;
    }
    .card .value {
      font-size: 18px;
      font-weight: 700;
    }
    .grid {
      display: grid;
      grid-template-columns: 1fr;
      gap: 16px;
    }
    .panel {
      padding: 16px;
      border: 1px solid var(--panel-border);
      border-radius: 20px;
      background: var(--panel);
      box-shadow: 0 20px 60px rgba(0, 0, 0, 0.24);
    }
    .panel-head {
      display: flex;
      justify-content: space-between;
      gap: 12px;
      align-items: center;
      margin-bottom: 12px;
    }
    .panel-title {
      margin: 0;
      font-size: 18px;
    }
    .panel-note {
      margin: 0;
      color: var(--muted);
      font-size: 13px;
    }
    #priceChart, #volumeChart {
      width: 100%;
      height: 420px;
    }
    #volumeChart {
      height: 250px;
    }
    .footer {
      margin-top: 12px;
      color: var(--muted);
      font-size: 12px;
    }
    @media (max-width: 900px) {
      .hero {
        grid-template-columns: 1fr;
      }
      #priceChart {
        height: 360px;
      }
    }
  </style>
</head>
<body>
  <main class="shell">
    <section class="hero">
      <div>
        <h1 class="title">__COMPANY_NAME__ 近一年交易面板</h1>
        <p class="subtitle">
          数据来源：Tushare 日线行情。时间范围：__FIRST_DATE__ 至 __LAST_DATE__。
          面板同时展示 K 线和成交量，便于观察趋势、波动与量价配合。
        </p>
      </div>
      <div class="stats">
        <div class="card">
          <div class="label">记录数</div>
          <div class="value" id="recordCount">-</div>
        </div>
        <div class="card">
          <div class="label">收盘区间</div>
          <div class="value">__MIN_CLOSE__ - __MAX_CLOSE__</div>
        </div>
      </div>
    </section>

    <section class="grid">
      <article class="panel">
        <div class="panel-head">
          <div>
            <h2 class="panel-title">K 线图</h2>
            <p class="panel-note">包含开盘、收盘、最高、最低价格</p>
          </div>
        </div>
        <div id="priceChart"></div>
      </article>

      <article class="panel">
        <div class="panel-head">
          <div>
            <h2 class="panel-title">成交量</h2>
            <p class="panel-note">成交量单位为手，便于与价格变化联动观察</p>
          </div>
        </div>
        <div id="volumeChart"></div>
      </article>
    </section>

    <div class="footer">本地静态页，打开 <code>smic_dashboard.html</code> 即可查看。</div>
  </main>

  <script>
    const rawData = __EMBEDDED_DATA__;
    const dates = rawData.map((row) => row.trade_date);
    const candles = rawData.map((row) => [row.open, row.close, row.low, row.high]);
    const volumes = rawData.map((row) => row.vol);
    const volumeColors = rawData.map((row) => row.close >= row.open ? "#36d399" : "#f87171");

    document.getElementById("recordCount").textContent = rawData.length.toString();

    const priceChart = echarts.init(document.getElementById("priceChart"));
    const volumeChart = echarts.init(document.getElementById("volumeChart"));

    const commonDataZoom = [
      { type: "inside", xAxisIndex: [0, 1], start: 65, end: 100 },
      { type: "slider", xAxisIndex: [0, 1], start: 65, end: 100, height: 24, bottom: 8 }
    ];

    priceChart.setOption({
      backgroundColor: "transparent",
      animation: true,
      title: {
        text: "__COMPANY_NAME__",
        left: 0,
        top: 0,
        textStyle: { color: "#e5eefc", fontSize: 14, fontWeight: 600 }
      },
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "cross" },
        backgroundColor: "rgba(8, 17, 31, 0.95)",
        borderColor: "rgba(148, 163, 184, 0.25)",
        textStyle: { color: "#e5eefc" },
        formatter: (params) => {
          const idx = params?.[0]?.dataIndex ?? 0;
          const row = rawData[idx];
          return [
            `<strong>${row.trade_date}</strong>`,
            `开盘: ${row.open}`,
            `收盘: ${row.close}`,
            `最高: ${row.high}`,
            `最低: ${row.low}`,
            `成交量: ${row.vol}`
          ].join("<br/>");
        }
      },
      axisPointer: {
        link: { xAxisIndex: "all" }
      },
      legend: {
        data: ["K 线", "MA5", "MA10", "MA20"],
        top: 24,
        right: 8,
        textStyle: { color: "#cbd5e1" }
      },
      grid: [
        { left: 70, right: 24, top: 72, height: "58%" },
        { left: 70, right: 24, top: "76%", height: "16%" }
      ],
      xAxis: [
        {
          type: "category",
          data: dates,
          scale: true,
          boundaryGap: false,
          axisLine: { lineStyle: { color: "rgba(148, 163, 184, 0.25)" } },
          axisLabel: { color: "#94a3b8", hideOverlap: true },
          splitLine: { show: false },
          min: "dataMin",
          max: "dataMax"
        },
        {
          type: "category",
          gridIndex: 1,
          data: dates,
          scale: true,
          boundaryGap: false,
          axisLine: { lineStyle: { color: "rgba(148, 163, 184, 0.25)" } },
          axisLabel: { color: "#94a3b8", hideOverlap: true },
          splitLine: { show: false },
          min: "dataMin",
          max: "dataMax"
        }
      ],
      yAxis: [
        {
          scale: true,
          axisLabel: { color: "#94a3b8" },
          splitLine: { lineStyle: { color: "rgba(148, 163, 184, 0.12)" } },
          position: "right"
        },
        {
          scale: true,
          gridIndex: 1,
          axisLabel: { color: "#94a3b8" },
          splitLine: { show: false },
          position: "right"
        }
      ],
      dataZoom: commonDataZoom,
      series: [
        {
          name: "K 线",
          type: "candlestick",
          data: candles,
          itemStyle: {
            color: "#36d399",
            color0: "#f87171",
            borderColor: "#36d399",
            borderColor0: "#f87171"
          }
        },
        {
          name: "MA5",
          type: "line",
          data: movingAverage(rawData, 5),
          smooth: true,
          showSymbol: false,
          lineStyle: { width: 1.5, color: "#60a5fa" }
        },
        {
          name: "MA10",
          type: "line",
          data: movingAverage(rawData, 10),
          smooth: true,
          showSymbol: false,
          lineStyle: { width: 1.5, color: "#f59e0b" }
        },
        {
          name: "MA20",
          type: "line",
          data: movingAverage(rawData, 20),
          smooth: true,
          showSymbol: false,
          lineStyle: { width: 1.5, color: "#a78bfa" }
        },
        {
          name: "成交量",
          type: "bar",
          xAxisIndex: 1,
          yAxisIndex: 1,
          data: volumes,
          itemStyle: {
            color: (params) => volumeColors[params.dataIndex]
          }
        }
      ]
    });

    volumeChart.setOption({
      backgroundColor: "transparent",
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow" },
        backgroundColor: "rgba(8, 17, 31, 0.95)",
        borderColor: "rgba(148, 163, 184, 0.25)",
        textStyle: { color: "#e5eefc" }
      },
      grid: { left: 70, right: 24, top: 24, bottom: 70 },
      xAxis: {
        type: "category",
        data: dates,
        axisLabel: { color: "#94a3b8", hideOverlap: true },
        axisLine: { lineStyle: { color: "rgba(148, 163, 184, 0.25)" } }
      },
      yAxis: {
        scale: true,
        axisLabel: { color: "#94a3b8" },
        splitLine: { lineStyle: { color: "rgba(148, 163, 184, 0.12)" } }
      },
      dataZoom: commonDataZoom,
      series: [{
        name: "成交量",
        type: "bar",
        data: volumes,
        barMaxWidth: 16,
        itemStyle: {
          color: (params) => volumeColors[params.dataIndex]
        }
      }]
    });

    function movingAverage(source, windowSize) {
      return source.map((_, index) => {
        if (index < windowSize - 1) return "-";
        let sum = 0;
        for (let i = index - windowSize + 1; i <= index; i += 1) {
          sum += source[i].close;
        }
        return Number((sum / windowSize).toFixed(2));
      });
    }

    window.addEventListener("resize", () => {
      priceChart.resize();
      volumeChart.resize();
    });
  </script>
</body>
</html>
"""

    return (
        template.replace("__COMPANY_NAME__", COMPANY_NAME)
        .replace("__FIRST_DATE__", first_date)
        .replace("__LAST_DATE__", last_date)
        .replace("__MIN_CLOSE__", f"{min_close:.2f}")
        .replace("__MAX_CLOSE__", f"{max_close:.2f}")
        .replace("__EMBEDDED_DATA__", embedded_data)
    )


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rows = fetch_daily_bars()
    OUTPUT_JSON.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    OUTPUT_HTML.write_text(render_html(rows), encoding="utf-8")
    print(f"Saved {len(rows)} rows to data/smic_1y_daily.json")
    print("Generated dashboard: smic_dashboard.html")


if __name__ == "__main__":
    main()
