/**
 * A list waiting to be saved while its owner gets a sign-in link by email. It stays
 * in this browser and is dropped after a day.
 */
export type Draft = { name: string; items: string[]; alerts: boolean };

type Store = Pick<Storage, "getItem" | "setItem" | "removeItem">;

const KEY = "list-to-save";
const DAY = 24 * 60 * 60 * 1000;

/** Returns false if the browser won't store it, as in some private windows. */
export function keepDraft(draft: Draft, store: Store, now = Date.now()): boolean {
  try {
    store.setItem(KEY, JSON.stringify({ ...draft, keptAt: now }));
    return true;
  } catch {
    return false;
  }
}

export function readDraft(store: Store, now = Date.now()): Draft | null {
  try {
    const { name, items, alerts, keptAt } = JSON.parse(store.getItem(KEY) ?? "null");
    if (now - keptAt < DAY && Array.isArray(items)) {
      return { name: String(name), items: items.map(String), alerts: alerts === true };
    }
  } catch {
    // Nothing kept, or something we can't read.
  }
  dropDraft(store);
  return null;
}

export function dropDraft(store: Store): void {
  try {
    store.removeItem(KEY);
  } catch {
    // Storage is turned off, so there is nothing to drop.
  }
}
