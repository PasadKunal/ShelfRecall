// Reads a spreadsheet in the visitor's browser. The file is never uploaded: only
// the lines made from it are sent, when the person checks the list.
import { MAX_ITEM_LENGTH } from "./list.ts";

export const MAX_FILE_BYTES = 5_000_000;
const MAX_CELL_LENGTH = 200;
// Some files start with a store name or a date before the column names.
const ROWS_TO_SEARCH_FOR_HEADER = 10;

/** Something the person can fix. The message is shown to them. */
export class FileProblem extends Error {}

export type Column = { index: number; label: string };
export type Table = { columns: Column[]; suggested: number[]; rows: string[][] };
export type Lines = { lines: string[]; repeated: number; shortened: number; damaged: number };

const KINDS = {
  brand: /^(?:brand|make|maker|manufacturer|mfr|mfg)(?: name)?$/,
  name: /^(?:items?|products?|title|(?:item|product) (?:name|title)|name)$/,
  description: /^(?:(?:item|product) )?(?:description|desc|details)$/,
  model: /^(?:model|mpn|(?:model|part|mfr part) (?:number|no|num)|model name)$/,
  barcode: /^(?:upc|ean|gtin|barcode|bar code)(?: (?:code|number|no))?$/,
};
type Kind = keyof typeof KINDS;

function kindOf(header: string): Kind | undefined {
  const text = header.toLowerCase().replace(/[^a-z]+/g, " ").trim();
  return (Object.keys(KINDS) as Kind[]).find((kind) => KINDS[kind].test(text));
}

function cellText(value: unknown): string {
  if (value instanceof Date) return value.toISOString().slice(0, 10);
  return String(value ?? "").replace(/\s+/g, " ").trim();
}

function decode(bytes: Uint8Array): string {
  if (bytes[0] === 0xff && bytes[1] === 0xfe) return new TextDecoder("utf-16le").decode(bytes);
  try {
    return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch {
    // How Excel on Windows often saves a CSV file.
    return new TextDecoder("windows-1252").decode(bytes);
  }
}

const startsWith = (bytes: Uint8Array, ...start: number[]) =>
  start.every((byte, index) => bytes[index] === byte);

async function readExcel(bytes: Uint8Array): Promise<unknown[][]> {
  const { default: readSheets } = await import("read-excel-file/universal");
  let sheets;
  try {
    sheets = await readSheets(new Blob([bytes as Uint8Array<ArrayBuffer>]));
  } catch {
    throw new FileProblem("This file couldn’t be opened. Save it as .xlsx or .csv and try again.");
  }
  return sheets.find(({ data }) => data.length > 0)?.data ?? [];
}

async function readText(bytes: Uint8Array): Promise<unknown[][]> {
  const text = decode(bytes);
  if (text.includes("\0") || text.startsWith("%PDF")) {
    throw new FileProblem("This isn’t a spreadsheet. Choose an .xlsx or .csv file.");
  }
  const { default: Papa } = await import("papaparse");
  return Papa.parse<string[]>(text, { skipEmptyLines: "greedy" }).data;
}

/** Turn a file into rows, and suggest the columns that say what each item is. */
export async function readSpreadsheet(bytes: Uint8Array): Promise<Table> {
  if (bytes.length > MAX_FILE_BYTES) {
    throw new FileProblem("This file is over 5 MB. Delete columns you don’t need, or split it.");
  }
  if (startsWith(bytes, 0xd0, 0xcf, 0x11, 0xe0)) {
    throw new FileProblem(
      "This is an older Excel file, or it has a password. Save it as .xlsx without a password.",
    );
  }
  const cells = startsWith(bytes, 0x50, 0x4b) ? await readExcel(bytes) : await readText(bytes);
  const rows = cells.map((row) => row.map(cellText)).filter((row) => row.some(Boolean));
  if (rows.length === 0) throw new FileProblem("This file is empty.");
  return findColumns(rows);
}

function findColumns(rows: string[][]): Table {
  const start = rows.slice(0, ROWS_TO_SEARCH_FOR_HEADER).findIndex((row) => row.some(kindOf));
  const header = start === -1 ? [] : rows[start];
  let body = rows.slice(start + 1);
  if (body.length === 0) throw new FileProblem("This file has column names but no items.");

  // A plain list, where a comma inside an item looked like a new column.
  if (header.filter(Boolean).length === 1 && kindOf(header[0])) {
    body = body.map((row) => [row.filter(Boolean).join(" ")]);
  }

  const width = body.reduce((most, row) => Math.max(most, row.length), 0);
  const columns = Array.from({ length: width }, (_, index) => ({
    index,
    label: header[index] || `Column ${columnLetters(index)}`,
  })).filter(({ index }) => body.some((row) => row[index]));

  const having = (kind: Kind) =>
    columns.filter(({ index }) => kindOf(header[index] ?? "") === kind).map(({ index }) => index);
  const names = having("name").length > 0 ? having("name") : having("description");
  let suggested = [...having("brand"), ...names, ...having("model"), ...having("barcode")];
  if (suggested.length === 0) {
    // No names we know, so take the columns that are mostly words or barcodes.
    suggested = columns
      .filter(({ index }) => {
        const filled = body.map((row) => row[index]).filter(Boolean);
        return filled.filter((text) => /[a-z]{2}|^\d{11,14}$/i.test(text)).length * 2 > filled.length;
      })
      .map(({ index }) => index);
  }
  return { columns, suggested, rows: body };
}

/** 0 -> "A", 26 -> "AA", as spreadsheets name them. */
function columnLetters(index: number): string {
  const last = String.fromCharCode(65 + (index % 26));
  return index < 26 ? last : columnLetters(Math.floor(index / 26) - 1) + last;
}

/** Make one line per row from the chosen columns, leaving out repeated lines. */
export function makeLines(rows: string[][], chosen: number[]): Lines {
  const lines = new Map<string, string>();
  let [repeated, shortened, damaged] = [0, 0, 0];
  for (const row of rows) {
    const parts: string[] = [];
    let cut = false;
    for (const index of chosen) {
      let part = row[index] ?? "";
      // Excel turns long barcodes into "8.85911E+11", which loses digits.
      if (/^\d(?:\.\d+)?E\+\d+$/i.test(part)) {
        damaged++;
        continue;
      }
      if (part.length > MAX_CELL_LENGTH) {
        part = part.slice(0, MAX_CELL_LENGTH).replace(/\s\S*$/, "");
        cut = true;
      }
      if (part) parts.push(part);
    }
    // "Graco" and "Graco stroller" become "Graco stroller".
    const lower = parts.map((part) => ` ${part.toLowerCase()} `);
    let line = parts
      .filter(
        (_, i) =>
          !lower.some((other, j) => j !== i && other.includes(lower[i]) && (other !== lower[i] || j < i)),
      )
      .join(" ");
    if (line.length > MAX_ITEM_LENGTH) {
      line = line.slice(0, MAX_ITEM_LENGTH).trim();
      cut = true;
    }
    if (!line) continue;
    const key = line.toLowerCase();
    if (lines.has(key)) {
      repeated++;
      continue;
    }
    lines.set(key, line);
    if (cut) shortened++;
  }
  return { lines: [...lines.values()], repeated, shortened, damaged };
}
