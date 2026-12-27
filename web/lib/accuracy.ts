// Scores for the final half of the test set. A test compares them with
// eval/results.md, so update both together.
export type Score = { hits: number; total: number };

export const TESTED = "2026-12-27";

export const CAUGHT: Score = { hits: 76, total: 100 };
export const CAUGHT_RANGE = [67, 83];
export const CAUGHT_BEFORE = 67;

export const BY_STYLE: { label: string; name: string; score: Score }[] = [
  { label: "Brand and product", name: "Brand and product", score: { hits: 46, total: 52 } },
  { label: "With a model number", name: "With a model number", score: { hits: 12, total: 14 } },
  { label: "Misspelled brand", name: "Brand with a typo", score: { hits: 11, total: 13 } },
  { label: "No brand", name: "No brand", score: { hits: 7, total: 21 } },
];

export const LIKELY_RIGHT: Score = { hits: 14, total: 17 };
export const SIMILAR_FLAGGED: Score = { hits: 19, total: 100 };
// 50 unrelated items and 94 everyday items.
export const UNRELATED_FLAGGED: Score = { hits: 0, total: 144 };

// Meat, poultry and egg products, checked against USDA notices.
export const FOOD = {
  caught: { hits: 31, total: 40 },
  range: [62, 88],
  similarFlagged: { hits: 9, total: 40 },
  everydayFlagged: { hits: 4, total: 40 },
};

export const percent = ({ hits, total }: Score) => Math.round((100 * hits) / total);
