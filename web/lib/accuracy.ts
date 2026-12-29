// Scores for the final tests. A test compares them with
// eval/results.md, so update both together.
export type Score = { hits: number; total: number };

export const TESTED = "2026-12-28";

export const CAUGHT: Score = { hits: 72, total: 100 };
export const CAUGHT_RANGE = [63, 80];
// The same matcher on the older test, which had been used many times.
export const CAUGHT_OLD_TEST: Score = { hits: 80, total: 100 };

// Of the missed ones, how many got "Need more detail" and not "No match found".
export const ASKED: Score = { hits: 8, total: 28 };

export const BY_STYLE: { label: string; name: string; score: Score }[] = [
  { label: "With a model number", name: "With a model number", score: { hits: 12, total: 12 } },
  { label: "Brand and product", name: "Brand and product", score: { hits: 46, total: 57 } },
  { label: "Misspelled brand", name: "Brand with a typo", score: { hits: 7, total: 10 } },
  { label: "No brand", name: "No brand", score: { hits: 7, total: 21 } },
];

export const LIKELY_RIGHT: Score = { hits: 17, total: 18 };
export const SIMILAR_FLAGGED: Score = { hits: 17, total: 100 };
export const UNRELATED_FLAGGED: Score = { hits: 0, total: 100 };

// The smaller tests, one for each other agency. "column" is its place in results.md.
export const OTHER_SETS = [
  {
    label: "Other food, medicine and cosmetics (FDA)",
    column: 3,
    caught: { hits: 33, total: 40 },
    range: [68, 91],
    similar: { hits: 4, total: 40 },
    everyday: { hits: 0, total: 40 },
  },
  {
    label: "Meat, poultry and eggs (USDA)",
    column: 4,
    caught: { hits: 35, total: 40 },
    range: [74, 95],
    similar: { hits: 11, total: 40 },
    everyday: { hits: 4, total: 40 },
  },
  {
    label: "Child car seats (NHTSA)",
    column: 5,
    caught: { hits: 27, total: 30 },
    range: [74, 97],
    similar: { hits: 3, total: 30 },
    everyday: { hits: 0, total: 15 },
  },
];

export const percent = ({ hits, total }: Score) => Math.round((100 * hits) / total);
