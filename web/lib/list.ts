export const MAX_ITEMS = 1000;
// These match the limits in api/shelfrecall_api/app.py.
export const ITEMS_PER_REQUEST = 200;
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

/** Long lists are sent to the API in groups. */
export function inGroups<T>(items: T[], size: number): T[][] {
  const groups = [];
  for (let start = 0; start < items.length; start += size) {
    groups.push(items.slice(start, start + size));
  }
  return groups;
}

/** Say what to fix, or return null if the list can be checked. */
export function findProblem(items: string[]): string | null {
  if (items.length === 0) return "Type or paste at least one item.";
  if (items.length > MAX_ITEMS) {
    return `Your list has ${items.length.toLocaleString("en-US")} items. Check up to ${MAX_ITEMS.toLocaleString("en-US")} at a time.`;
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
