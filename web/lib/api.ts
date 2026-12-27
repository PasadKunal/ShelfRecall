import "server-only";

export type Answer = "Likely match" | "Check this" | "No match found";

export type Match = {
  answer: Answer;
  recall_number: string;
  title: string;
  url: string;
  recall_date: string;
  reasons: string[];
};

export type Result = { item: string; answer: Answer; note: string; matches: Match[] };

export type Source = {
  source: string;
  recalls: number;
  newest_recall: string;
  last_updated: string;
};

export type CheckResponse = { results: Result[]; sources: Source[]; notice: string };

const API_URL = process.env.API_URL ?? "http://127.0.0.1:8000";

// The free API server sleeps when idle and takes about a minute to wake.
const TIMEOUT_MS = 100_000;

export class TooManyRequests extends Error {}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(API_URL + path, {
    ...init,
    cache: "no-store",
    signal: AbortSignal.timeout(TIMEOUT_MS),
  });
  if (response.status === 429) throw new TooManyRequests();
  if (!response.ok) throw new Error(`API answered ${response.status} for ${path}`);
  return response.json();
}

export function checkItems(items: string[], visitor: string): Promise<CheckResponse> {
  return request("/check", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Site-Key": process.env.SITE_KEY ?? "",
      "X-Visitor": visitor,
    },
    body: JSON.stringify({ items }),
  });
}

export function getSources(): Promise<Source[]> {
  return request("/sources");
}
