import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { Workbook, SpreadsheetFile } from "@oai/artifact-tool";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, "..");
const inputPath = path.join(rootDir, "data", "smic_1y_daily.json");
const outputDir = path.join(rootDir, "outputs", "smic_excel");
const outputPath = path.join(outputDir, "smic_1y_daily.xlsx");

const sourceUrl = "https://api.tushare.pro/mcp/";
const rows = JSON.parse(await fs.readFile(inputPath, "utf8"));

function formatTradeDate(value) {
  return `${value.slice(0, 4)}-${value.slice(4, 6)}-${value.slice(6, 8)}`;
}

function toExcelDate(yyyymmdd) {
  const year = Number(yyyymmdd.slice(0, 4));
  const month = Number(yyyymmdd.slice(4, 6)) - 1;
  const day = Number(yyyymmdd.slice(6, 8));
  return new Date(Date.UTC(year, month, day));
}

function movingAverage(values, windowSize, index) {
  if (index < windowSize - 1) return null;
  let sum = 0;
  for (let i = index - windowSize + 1; i <= index; i += 1) {
    sum += values[i].close;
  }
  return Number((sum / windowSize).toFixed(2));
}

const workbook = Workbook.create();
const dataSheet = workbook.worksheets.add("Data");

dataSheet.showGridLines = false;

const headers = [
  "Trade Date",
  "Excel Date",
  "Open",
  "High",
  "Low",
  "Close",
  "Volume",
  "Amount",
  "MA5",
  "MA10",
  "MA20",
  "Source",
];

const dataRows = rows.map((row, index) => [
  formatTradeDate(row.trade_date),
  toExcelDate(row.trade_date),
  row.open,
  row.high,
  row.low,
  row.close,
  row.vol,
  row.amount,
  movingAverage(rows, 5, index),
  movingAverage(rows, 10, index),
  movingAverage(rows, 20, index),
  sourceUrl,
]);

dataSheet.getRangeByIndexes(0, 0, 1, headers.length).values = [headers];
dataSheet.getRangeByIndexes(1, 0, dataRows.length, headers.length).values = dataRows;
dataSheet.getRange(`B2:B${dataRows.length + 1}`).setNumberFormat("yyyy-mm-dd");
dataSheet.getRange(`C2:K${dataRows.length + 1}`).setNumberFormat("#,##0.00");
dataSheet.getRange(`G2:H${dataRows.length + 1}`).setNumberFormat("#,##0.00");
dataSheet.getRange(`A1:L${dataRows.length + 1}`).format.borders = {
  preset: "all",
  style: "thin",
  color: "#D1D5DB",
};
dataSheet.getRange("A1:L1").format = {
  fill: "#0F172A",
  font: { bold: true, color: "#FFFFFF" },
};
dataSheet.getRange("A:A").format.columnWidth = 14;
dataSheet.getRange("B:B").format.columnWidth = 14;
dataSheet.getRange("C:L").format.columnWidth = 12;
dataSheet.tables.add(`A1:L${dataRows.length + 1}`, true, "SmicDailyTable");
dataSheet.freezePanes.freezeRows(1);

await fs.mkdir(outputDir, { recursive: true });
const xlsx = await SpreadsheetFile.exportXlsx(workbook);
await xlsx.save(outputPath);

console.log(`Saved workbook to ${outputPath}`);
