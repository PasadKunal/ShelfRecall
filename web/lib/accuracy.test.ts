import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import {
  ASKED,
  BY_STYLE,
  CAUGHT,
  CAUGHT_RANGE,
  LIKELY_RIGHT,
  OTHER_SETS,
  SIMILAR_FLAGGED,
  UNRELATED_FLAGGED,
} from "./accuracy.ts";

const results = readFileSync(new URL("../../eval/results.md", import.meta.url), "utf8");
const current = results.split(/^## /m).find((part) => part.startsWith("Current scores"));

// The first row with this name is in the table for the final half.
function row(name: string): string[] {
  const line = current?.split("\n").find((text) => text.startsWith(`| ${name} |`));
  assert.ok(line, `no row called ${name}`);
  return line.split("|").map((cell) => cell.trim());
}

const text = ({ hits, total }: { hits: number; total: number }) => `${hits} of ${total}`;
const withRange = (score: typeof CAUGHT, range: number[]) =>
  `${text(score)} (${range.join("% to ")}%)`;

test("the accuracy page shows the recorded scores", () => {
  assert.equal(row("Catch rate")[2], withRange(CAUGHT, CAUGHT_RANGE));
  assert.ok(row('Precision of "Likely match"')[2].startsWith(`${text(LIKELY_RIGHT)} `));
  assert.ok(row("False flags, similar products")[2].startsWith(`${text(SIMILAR_FLAGGED)} `));
  const [unrelated, everyday] = ["unrelated", "everyday"].map((kind) =>
    row(`False flags, ${kind} items`)[2].match(/^(\d+) of (\d+) /)!.slice(1).map(Number),
  );
  assert.deepEqual(
    { hits: unrelated[0] + everyday[0], total: unrelated[1] + everyday[1] },
    UNRELATED_FLAGGED,
  );
  assert.equal(row("Missed, but asked for more detail")[2], text(ASKED));
  assert.equal(ASKED.total, CAUGHT.total - CAUGHT.hits);
  for (const { name, score } of BY_STYLE) assert.equal(row(name)[2], text(score));
});

test("the accuracy page shows the recorded scores for the other agencies", () => {
  for (const { column, caught, range, similar, everyday } of OTHER_SETS) {
    assert.equal(row("Catch rate")[column], withRange(caught, range));
    assert.ok(row("False flags, similar products")[column].startsWith(`${text(similar)} `));
    assert.ok(row("False flags, everyday items")[column].startsWith(`${text(everyday)} `));
  }
});

test("the styles add up to every recalled product", () => {
  const sum = (key: "hits" | "total") => BY_STYLE.reduce((all, { score }) => all + score[key], 0);
  assert.deepEqual({ hits: sum("hits"), total: sum("total") }, CAUGHT);
});
