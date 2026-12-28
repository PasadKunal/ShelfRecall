import assert from "node:assert/strict";
import { test } from "node:test";

import { dropDraft, keepDraft, readDraft } from "./draft.ts";
import { signInEmail } from "./sign-in-email.ts";

function makeStore() {
  const kept = new Map<string, string>();
  return {
    getItem: (key: string) => kept.get(key) ?? null,
    setItem: (key: string, value: string) => void kept.set(key, value),
    removeItem: (key: string) => void kept.delete(key),
    kept,
  };
}

const draft = { name: "Room 1", items: ["crib", "high chair"], alerts: true };

test("a draft comes back until it is dropped", () => {
  const store = makeStore();
  assert.equal(keepDraft(draft, store), true);
  assert.deepEqual(readDraft(store), draft);
  dropDraft(store);
  assert.equal(readDraft(store), null);
});

test("a draft is removed after a day", () => {
  const store = makeStore();
  keepDraft(draft, store, 0);
  assert.equal(readDraft(store, 25 * 60 * 60 * 1000), null);
  assert.equal(store.kept.size, 0);
});

test("a damaged draft or blocked storage is ignored", () => {
  const store = makeStore();
  store.setItem("list-to-save", "{oops");
  assert.equal(readDraft(store), null);
  const blocked = () => {
    throw new Error("blocked");
  };
  const none = { getItem: blocked, setItem: blocked, removeItem: blocked };
  assert.equal(keepDraft(draft, none), false);
  assert.equal(readDraft(none), null);
});

test("the sign-in secret is only in the part of the link that is never sent", () => {
  const { text, subject } = signInEmail("https://shelfrecall.vercel.app", "SECRET");
  const [link] = text.match(/https:\S+/)!;
  const { pathname, search, hash } = new URL(link);
  assert.deepEqual([pathname, search, hash], ["/sign-in", "", "#SECRET"]);
  assert.ok(!subject.includes("SECRET"));
});
