import assert from "node:assert/strict";
import { test } from "node:test";

import { longName, oldestUpdate, shortNames } from "./sources.ts";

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
