"use client";

import { type ChangeEvent, useState } from "react";

import { MAX_ITEMS } from "@/lib/list";
import {
  FileProblem,
  type Lines,
  makeLines,
  MAX_FILE_BYTES,
  readSpreadsheet,
  type Table,
} from "@/lib/spreadsheet";

type Loaded = { name: string; table: Table; chosen: number[]; made: Lines };

const plural = (count: number, one: string, many: string) =>
  `${count.toLocaleString("en-US")} ${count === 1 ? one : many}`;

function summary({ name, made }: Loaded): string {
  const { lines, repeated, shortened, damaged } = made;
  const parts = [`${plural(lines.length, "item", "items")} from ${name}.`];
  if (lines.length > MAX_ITEMS) {
    parts.push(
      `Only the first ${MAX_ITEMS.toLocaleString("en-US")} are in the list. Put the rest in another file.`,
    );
  }
  if (repeated > 0) parts.push(`${plural(repeated, "repeated row was", "repeated rows were")} left out.`);
  if (shortened > 0) parts.push(`${plural(shortened, "long item was", "long items were")} shortened.`);
  if (damaged > 0) {
    parts.push(
      `${plural(damaged, "barcode was", "barcodes were")} left out, because the file has them as rounded numbers like 8.85E+11.`,
    );
  }
  return parts.join(" ");
}

/** Reads a file in the browser and fills the list with it. Nothing is sent. */
export function Upload({ onList }: { onList: (text: string) => void }) {
  const [loaded, setLoaded] = useState<Loaded>();
  const [problem, setProblem] = useState("");

  function use(name: string, table: Table, chosen: number[]) {
    const made = makeLines(table.rows, chosen);
    setLoaded({ name, table, chosen, made });
    onList(made.lines.slice(0, MAX_ITEMS).join("\n"));
  }

  async function open(event: ChangeEvent<HTMLInputElement>) {
    const input = event.target;
    const file = input.files?.[0];
    if (!file) return;
    setProblem("");
    try {
      // One byte more than allowed is enough to know that it's too big.
      const bytes = new Uint8Array(await file.slice(0, MAX_FILE_BYTES + 1).arrayBuffer());
      const table = await readSpreadsheet(bytes);
      use(file.name, table, table.suggested);
    } catch (error) {
      setLoaded(undefined);
      setProblem(
        error instanceof FileProblem ? error.message : "This file couldn’t be read. Try again.",
      );
    } finally {
      // So the same file can be chosen again after it was fixed.
      input.value = "";
    }
  }

  function toggle(index: number) {
    if (!loaded) return;
    const { name, table, chosen } = loaded;
    use(name, table, chosen.includes(index) ? chosen.filter((i) => i !== index) : [...chosen, index]);
  }

  return (
    <div className="upload">
      {/* No name on the input, so the form never sends the file. */}
      <label className="file">
        <input type="file" accept=".xlsx,.csv,.tsv,.txt" onChange={open} />
        Choose a spreadsheet
      </label>
      <span className="hint">Excel or CSV. The file stays on your device.</span>
      <div role="alert">{problem && <p className="problem">{problem}</p>}</div>
      <div role="status">{loaded && <p>{summary(loaded)}</p>}</div>
      {loaded && (
        <fieldset>
          <legend>Columns to use</legend>
          {loaded.table.columns.map(({ index, label }) => (
            <label key={index}>
              <input
                type="checkbox"
                checked={loaded.chosen.includes(index)}
                onChange={() => toggle(index)}
              />
              {label}
            </label>
          ))}
          <p className="hint">Changing these fills the list again and replaces your edits.</p>
        </fieldset>
      )}
    </div>
  );
}
