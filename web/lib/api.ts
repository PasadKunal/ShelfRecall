import "server-only";

import { inGroups, ITEMS_PER_REQUEST } from "@/lib/list";

export type Answer = "Likely match" | "Check this" | "Need more detail" | "No match found";

export type Match = {
  answer: Answer;
  recall_number: string;
  title: string;
  url: string;
  recall_date: string;
  reasons: string[];
  /** Only on saved lists: found since the owner last looked. */
  id?: number;
  new?: boolean;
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

export class ApiError extends Error {
  constructor(
    readonly status: number,
    path: string,
  ) {
    super(`API answered ${status} for ${path}`);
  }
}

/** For the website's server only. The key proves the request came from us. */
export async function request<T>(path: string, init?: RequestInit & { headers?: Record<string, string> }): Promise<T> {
  const response = await fetch(API_URL + path, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      "X-Site-Key": process.env.SITE_KEY ?? "",
      ...init?.headers,
    },
    cache: "no-store",
    signal: AbortSignal.timeout(TIMEOUT_MS),
  });
  if (!response.ok) throw new ApiError(response.status, path);
  return response.status === 204 ? (undefined as T) : response.json();
}

/** All or nothing: if one group fails, no answers are shown for the others. */
export async function checkItems(items: string[], visitor: string): Promise<CheckResponse> {
  const responses = [];
  for (const group of inGroups(items, ITEMS_PER_REQUEST)) {
    responses.push(await checkGroup(group, visitor));
  }
  return { ...responses[0], results: responses.flatMap(({ results }) => results) };
}

function checkGroup(items: string[], visitor: string): Promise<CheckResponse> {
  return request("/check", {
    method: "POST",
    headers: { "X-Visitor": visitor },
    body: JSON.stringify({ items }),
  });
}

export function getSources(): Promise<Source[]> {
  return request("/sources");
}
