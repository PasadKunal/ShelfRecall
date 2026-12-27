import assert from "node:assert/strict";
import { test } from "node:test";

import { findProblem, formatDate, inGroups, MAX_ITEM_LENGTH, MAX_ITEMS, parseList } from "./list.ts";

test("one item per line, without bullets, blanks or spreadsheet tabs", () => {
  const text = "- graco stroller\r\n\n  • wooden crib \nheater\tmodel 12\n";
  assert.deepEqual(parseList(text), ["graco stroller", "wooden crib", "heater model 12"]);
});

test("a hyphen inside an item is kept", () => {
  assert.deepEqual(parseList("fisher-price swing"), ["fisher-price swing"]);
});

test("problems are explained", () => {
  assert.match(findProblem([])!, /at least one/);
  assert.match(findProblem(Array(MAX_ITEMS + 1).fill("crib"))!, /1,001 items/);
  assert.match(findProblem(["crib", "x".repeat(MAX_ITEM_LENGTH + 1)])!, /Item 2/);
  assert.equal(findProblem(["crib"]), null);
});

test("groups keep every item, in order", () => {
  assert.deepEqual(inGroups([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]]);
});

test("dates don't shift by a day", () => {
  assert.equal(formatDate("2026-12-17"), "December 17, 2026");
});
