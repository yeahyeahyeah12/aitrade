# SMIC Trading Data

This repository contains one year of daily trading data for SMIC (`688981.SH`), fetched from Tushare and exported for browsing and analysis.

## Files

- `data/smic_1y_daily.json`: raw daily trading data in JSON format.
- `outputs/smic_excel/smic_1y_daily.xlsx`: Excel workbook with the data table.
- `smic_dashboard.html`: static HTML dashboard for browser viewing.
- `build_smic_dashboard.py`: script for refreshing the JSON data and HTML dashboard.

## Refresh Data

Set a Tushare token before running the refresh script:

```powershell
$env:TUSHARE_TOKEN = "your_tushare_token"
python build_smic_dashboard.py
```

The Excel workbook in `outputs/smic_excel/` is a data-only workbook without charts.
