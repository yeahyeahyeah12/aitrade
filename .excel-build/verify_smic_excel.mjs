import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, "..");
const inputPath = path.join(rootDir, "outputs", "smic_excel", "smic_1y_daily.xlsx");
const previewPath = path.join(rootDir, "outputs", "smic_excel", "smic_1y_daily_data.png");

const blob = await FileBlob.load(inputPath);
const workbook = await SpreadsheetFile.importXlsx(blob);

console.log(
  (await workbook.inspect({
    kind: "sheet,table,drawing",
    maxChars: 6000,
    tableMaxRows: 4,
    tableMaxCols: 6,
  })).ndjson,
);

const preview = await workbook.render({
  sheetName: "Data",
  autoCrop: "all",
  scale: 1,
  format: "png",
});
await fs.writeFile(previewPath, new Uint8Array(await preview.arrayBuffer()));
console.log(`Preview written to ${previewPath}`);
