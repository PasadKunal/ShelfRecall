import assert from "node:assert/strict";
import { test } from "node:test";

import { longName, oldestUpdate, shortNames, staleSources } from "./sources.ts";

const cpsc = { source: "cpsc", last_updated: "2026-12-27T10:00:00Z" };
const fsis = { source: "fsis", last_updated: "2026-12-20T10:00:00Z" };

test("only sources that are loaded are named", () => {
  assert.equal(shortNames([cpsc]), "CPSC");
  assert.equal(shortNames([cpsc, fsis]), "CPSC and USDA");
  const fda = { ...cpsc, source: "fda" };
  assert.equal(shortNames([cpsc, fda, fsis]), "CPSC, FDA, and USDA");
  assert.match(longName("fsis"), /last five years/);
});

test("the oldest update is shown when a source is behind", () => {
  assert.equal(oldestUpdate([cpsc, fsis]), fsis.last_updated);
});

test("a source is stale after two missed days, not after one late one", () => {
  const at = (time: string) => staleSources([cpsc, fsis], Date.parse(time)).map((s) => s.source);
  assert.deepEqual(at("2026-12-20T11:00:00Z"), []);
  assert.deepEqual(at("2026-12-22T21:00:00Z"), []);
  assert.deepEqual(at("2026-12-23T00:00:00Z"), ["fsis"]);
  assert.deepEqual(at("2026-12-30T00:00:00Z"), ["cpsc", "fsis"]);
});
