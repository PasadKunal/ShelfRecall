import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import {
  BY_STYLE,
  CAUGHT,
  CAUGHT_BEFORE,
  CAUGHT_RANGE,
  FOOD,
  LIKELY_RIGHT,
  percent,
  SIMILAR_FLAGGED,
  UNRELATED_FLAGGED,
} from "./accuracy.ts";

const results = readFileSync(new URL("../../eval/results.md", import.meta.url), "utf8");

function row(name: string, section = "Second matcher"): string[] {
  const text = results.split(/^## /m).find((part) => part.startsWith(section));
  assert.ok(text, `no section called ${section}`);
  const line = text.split("\n").find((other) => other.startsWith(`| ${name} |`));
  assert.ok(line, `no row called ${name}`);
  return line.split("|").map((cell) => cell.trim());
}

test("the accuracy page shows the recorded scores", () => {
  // Columns: name, goal, tuning half, final half, final half before.
  const caught = row("Catch rate");
  assert.equal(caught[4], `${percent(CAUGHT)}% (${CAUGHT_RANGE.join(" to ")})`);
  assert.equal(caught[5], `${CAUGHT_BEFORE}%`);
  assert.ok(
    row('Precision of "Likely match"')[4].includes(`${LIKELY_RIGHT.hits} of ${LIKELY_RIGHT.total}`),
  );
  assert.ok(row("False flags, similar products")[4].startsWith(`${percent(SIMILAR_FLAGGED)}% `));
  for (const name of ["unrelated", "everyday"]) {
    assert.ok(row(`False flags, ${name} items`)[4].startsWith(`${percent(UNRELATED_FLAGGED)}% `));
  }
  for (const { name, score } of BY_STYLE) {
    assert.equal(row(name)[3], `${score.hits} of ${score.total}`);
  }
});

test("the accuracy page shows the recorded food scores", () => {
  // Columns: name, tuning half, final half.
  const { caught, range, similarFlagged, everydayFlagged } = FOOD;
  const cell = (name: string) => row(name, "Meat, poultry and eggs")[3];
  assert.equal(cell("Catch rate"), `${caught.hits} of ${caught.total} (${range.join("% to ")}%)`);
  for (const [name, score] of [
    ["False flags, similar products", similarFlagged],
    ["False flags, everyday items", everydayFlagged],
  ] as const) {
    assert.ok(cell(name).startsWith(`${score.hits} of ${score.total} `));
  }
});

test("the styles add up to every recalled product", () => {
  const sum = (key: "hits" | "total") => BY_STYLE.reduce((all, { score }) => all + score[key], 0);
  assert.deepEqual({ hits: sum("hits"), total: sum("total") }, CAUGHT);
});
