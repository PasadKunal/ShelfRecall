import "server-only";

import { cookies } from "next/headers";

import { ApiError, request, type CheckResponse } from "@/lib/api";

export type ListSummary = {
  id: string;
  name: string;
  alerts: boolean;
  checked_at: string;
  items: number;
  likely: number;
  matched: number;
  unclear: number;
  new: number;
};

export type Account = { email: string; lists: ListSummary[] };

export type SavedList = CheckResponse & {
  id: string;
  name: string;
  alerts: boolean;
  checked_at: string;
};

export type ListDetails = { name: string; items: string[]; alerts: boolean };

/** Saved lists stay hidden until there is a way to email sign-in links. */
export const accountsOn =
  Boolean(process.env.GMAIL_USER) || process.env.NODE_ENV === "development";

const COOKIE = "session";
const SESSION_SECONDS = 30 * 24 * 60 * 60;

async function asUser<T>(path: string, method = "GET", body?: object): Promise<T> {
  const session = (await cookies()).get(COOKIE)?.value;
  if (!session) throw new ApiError(401, path);
  return request(path, {
    method,
    headers: { "X-Session": session },
    body: body && JSON.stringify(body),
  });
}

const listPath = (id: string) => `/lists/${encodeURIComponent(id)}`;

export async function createSignInToken(email: string, visitor: string): Promise<string> {
  const { token } = await request<{ token: string }>("/sign-in-links", {
    method: "POST",
    headers: { "X-Visitor": visitor },
    body: JSON.stringify({ email }),
  });
  return token;
}

export async function startSession(token: string): Promise<void> {
  const session = await request<{ token: string }>("/sessions", {
    method: "POST",
    body: JSON.stringify({ token }),
  });
  (await cookies()).set(COOKIE, session.token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    maxAge: SESSION_SECONDS,
    path: "/",
  });
}

export async function endSession(): Promise<void> {
  await asUser("/sessions", "DELETE");
  (await cookies()).delete(COOKIE);
}

export async function deleteAccount(): Promise<void> {
  await asUser("/account", "DELETE");
  (await cookies()).delete(COOKIE);
}

/** Null means nobody is signed in. */
export async function getAccount(): Promise<Account | null> {
  return asUser<Account>("/account").catch(nullFor(401));
}

/** Null means nobody is signed in, or it isn't their list. */
export async function getList(id: string): Promise<SavedList | null> {
  return asUser<SavedList>(listPath(id)).catch(nullFor(401, 404, 422));
}

function nullFor(...statuses: number[]) {
  return (error: unknown) => {
    if (error instanceof ApiError && statuses.includes(error.status)) return null;
    throw error;
  };
}

export async function createList(details: ListDetails): Promise<string> {
  return (await asUser<{ id: string }>("/lists", "POST", details)).id;
}

export const updateList = (id: string, details: ListDetails) =>
  asUser<void>(listPath(id), "PUT", details);

export const deleteList = (id: string) => asUser<void>(listPath(id), "DELETE");

/** From the link in an alert email. Returns false if the link is wrong. */
export async function stopAlerts(token: string): Promise<boolean> {
  try {
    await request<void>("/stop-alerts", { method: "POST", body: JSON.stringify({ token }) });
    return true;
  } catch (error) {
    if (error instanceof ApiError && [404, 422].includes(error.status)) return false;
    throw error;
  }
}

export const markSeen = (id: string, matches: number[]) =>
  asUser<void>(`${listPath(id)}/seen`, "POST", { matches });
