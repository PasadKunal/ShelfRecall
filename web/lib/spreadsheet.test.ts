import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { FileProblem, makeLines, MAX_FILE_BYTES, readSpreadsheet } from "./spreadsheet.ts";

const bytes = (text: string) => new TextEncoder().encode(text);

async function linesFrom(file: Uint8Array): Promise<string[]> {
  const { rows, suggested } = await readSpreadsheet(file);
  return makeLines(rows, suggested).lines;
}

test("an Excel file with a title, an empty sheet and extra columns", async () => {
  const file = new Uint8Array(readFileSync(new URL("fixtures/stock.xlsx", import.meta.url)));
  const table = await readSpreadsheet(file);
  assert.deepEqual(
    table.columns.map(({ label }) => label),
    ["Qty", "Product Name", "Brand", "Model #", "UPC", "Price", "Received"],
  );
  const { lines, repeated } = makeLines(table.rows, table.suggested);
  // Brand first, no price or quantity, and the repeated seat only once.
  assert.deepEqual(lines, [
    "Graco Extend2Fit car seat",
    "Fisher-Price swing CHM84 887961234567",
    "wooden crib",
  ]);
  assert.equal(repeated, 1);
});

test("a CSV file with quotes, semicolons or tabs", async () => {
  const expected = ["Dewalt saw, cordless", "Kwopel pizza"];
  for (const sep of [",", ";", "\t"]) {
    const text = `Brand${sep}Item${sep}Qty\r\nDewalt${sep}"saw, cordless"${sep}1\r\nKwopel${sep}pizza${sep}2`;
    assert.deepEqual(await linesFrom(bytes(text)), expected);
  }
});

test("a file without column names uses the columns with words", async () => {
  assert.deepEqual(await linesFrom(bytes("2,graco stroller,9.99\n1,wooden crib,40\n")), [
    "graco stroller",
    "wooden crib",
  ]);
});

test("a plain list keeps commas inside an item together", async () => {
  assert.deepEqual(await linesFrom(bytes("Items\ncrib, wooden\nheater\nfan, box\n")), [
    "crib wooden",
    "heater",
    "fan box",
  ]);
});

test("a description is only used when there is no product name", async () => {
  assert.deepEqual(await linesFrom(bytes("Product,Description\ncrib,Slight scratch\n")), ["crib"]);
  assert.deepEqual(await linesFrom(bytes("SKU,Description\nA1,wooden crib\n")), ["wooden crib"]);
});

test("Windows and UTF-16 files keep their accents", async () => {
  const windows = new Uint8Array([...bytes("Item\nCaf"), 0xe9, ...bytes(" table\n")]);
  assert.deepEqual(await linesFrom(windows), ["Café table"]);
  const utf16 = new Uint8Array(Buffer.from("\ufeffItem\nCafé table\n", "utf16le"));
  assert.deepEqual(await linesFrom(utf16), ["Café table"]);
});

test("barcodes damaged by Excel are left out and counted", async () => {
  const { rows, suggested } = await readSpreadsheet(bytes("Item,UPC\ncrib,8.85911E+11\n"));
  const { lines, damaged } = makeLines(rows, suggested);
  assert.deepEqual([lines, damaged], [["crib"], 1]);
});

test("long text is shortened, but the barcode stays", () => {
  const { lines, shortened } = makeLines([["word ".repeat(100).trim(), "012345678905"]], [0, 1]);
  assert.equal(shortened, 1);
  assert.match(lines[0], /word 012345678905$/);
});

test("files that can't be read say what to do", async () => {
  const broken = new Uint8Array([0x50, 0x4b, 3, 4, 1, 2, 3]);
  const cases: [Uint8Array, RegExp][] = [
    [bytes(""), /empty/],
    [bytes("Brand,Item\n"), /no items/],
    [bytes("%PDF-1.7 something"), /isn’t a spreadsheet/],
    [new Uint8Array([0xff, 0xd8, 0, 0, 1]), /isn’t a spreadsheet/],
    [new Uint8Array([0xd0, 0xcf, 0x11, 0xe0]), /older Excel/],
    [broken, /couldn’t be opened/],
    [new Uint8Array(MAX_FILE_BYTES + 1), /5 MB/],
  ];
  for (const [file, message] of cases) {
    await assert.rejects(readSpreadsheet(file), (error) => {
      assert.ok(error instanceof FileProblem);
      assert.match(error.message, message);
      return true;
    });
  }
});
