# 7. Read spreadsheets in the browser

Date: 2026-12-27

## Decision

People can choose an Excel (.xlsx), CSV or text file. The browser reads it and fills the
list with one line per row. Only those lines are sent, when the person presses "Check my
list".

## Why not upload the file

- Inventories hold prices, donor names and other things we don't need. What we never
  receive can't leak.
- A spreadsheet from a stranger is risky for a server to open. A small file can unpack
  into gigabytes. In the browser it can only slow down the person who chose it.
- The API stays the same.

The cost is a slightly bigger page. The two readers, `read-excel-file` and `papaparse`,
are only downloaded once someone chooses a file.

## How a row becomes a line

- The column names are looked for in the first ten rows, since many files start with a
  title. Brand, product name, model and barcode are used, in that order. A description is
  used only when there is no product name.
- If no name is recognized, columns that are mostly words or barcodes are used.
- The person sees the lines, can edit them and can change the columns.
- Repeated lines are left out. So are barcodes that Excel rounded to 8.85911E+11, because
  the missing digits can't be recovered. The page says how many.
- Only the first sheet with data is read.

## Limits

A file can be 5 MB and a list 1,000 items. The website sends the API 200 at a time. If any
group fails, no answers are shown, so a half-checked list can't look finished.

Older .xls files and files with a password have to be saved again first.
