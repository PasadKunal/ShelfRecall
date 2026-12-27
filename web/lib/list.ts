// These match the limits in api/shelfrecall_api/app.py.
export const MAX_ITEMS = 200;
export const MAX_ITEM_LENGTH = 300;

/** Split pasted text into items: one per line, without bullets or blank lines. */
export function parseList(text: string): string[] {
  return text
    .split(/\r?\n/)
    .map((line) =>
      line
        .replace(/^\s*[-*•]\s+/, "")
        .replace(/\s+/g, " ")
        .trim(),
    )
    .filter(Boolean);
}

/** Say what to fix, or return null if the list can be checked. */
export function findProblem(items: string[]): string | null {
  if (items.length === 0) return "Type or paste at least one item.";
  if (items.length > MAX_ITEMS) {
    return `Your list has ${items.length} items. Check up to ${MAX_ITEMS} at a time.`;
  }
  const long = items.findIndex((item) => item.length > MAX_ITEM_LENGTH);
  if (long !== -1) {
    return `Item ${long + 1} is too long. Keep each item under ${MAX_ITEM_LENGTH} characters, one per line.`;
  }
  return null;
}

/** Dates such as "2026-12-17" have no time zone, so they are read as UTC. */
export function formatDate(value: string): string {
  return new Date(value).toLocaleDateString("en-US", {
    dateStyle: "long",
    timeZone: "UTC",
  });
}
