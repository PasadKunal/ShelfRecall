"use server";

import { headers } from "next/headers";
import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

import * as accounts from "@/lib/accounts";
import { ApiError } from "@/lib/api";
import type { Draft } from "@/lib/draft";
import { sendSignInLink } from "@/lib/email";
import { findProblem, parseList } from "@/lib/list";

export type LinkState =
  | { status: "idle" }
  | { status: "error"; message: string }
  | { status: "sent"; email: string };

export type SaveState =
  | { status: "idle" }
  | { status: "error"; message: string; signedIn?: boolean }
  | { status: "signed-out" }
  | { status: "saved"; id: string };

const statusOf = (error: unknown) => (error instanceof ApiError ? error.status : 0);

/** The type of error only. A message could quote an address or an item. */
function log(what: string, error: unknown) {
  const kind = error instanceof ApiError ? error.message : error instanceof Error ? error.name : "";
  console.error(`${what}:`, kind);
}

export async function sendLink(form: FormData): Promise<LinkState> {
  const email = String(form.get("email") ?? "").trim();
  try {
    const visitor = (await headers()).get("x-real-ip") ?? "";
    await sendSignInLink(email, await accounts.createSignInToken(email, visitor));
    return { status: "sent", email };
  } catch (error) {
    const status = statusOf(error);
    if (status === 422) {
      return { status: "error", message: "Enter a full email address, such as name@example.com." };
    }
    if (status === 429) {
      return { status: "error", message: "Too many links were requested. Wait an hour and try again." };
    }
    log("Sign-in email failed", error);
    return { status: "error", message: "The email couldn’t be sent. Try again in a few minutes." };
  }
}

/** Sign in, and save the list that was waiting for it. */
export async function signIn(token: string, draft: Draft | null): Promise<SaveState> {
  try {
    await accounts.startSession(String(token));
  } catch (error) {
    if ([401, 422].includes(statusOf(error))) {
      return {
        status: "error",
        message: "This link has expired or was already used. Ask for a new one.",
      };
    }
    log("Sign-in failed", error);
    return { status: "error", message: "We couldn’t sign you in. Try again in a few minutes." };
  }
  if (!draft) return { status: "idle" };
  const answer = await saveList(draft);
  return answer.status === "error" ? { ...answer, signedIn: true } : answer;
}

function readDetails(details: Draft): Draft | string {
  const name = String(details.name).replace(/\s+/g, " ").trim();
  if (!name) return "Give the list a name.";
  if (name.length > 80) return "Keep the name under 80 characters.";
  const items = parseList(details.items.map(String).join("\n"));
  return findProblem(items) ?? { name, items, alerts: details.alerts === true };
}

function saveProblem(error: unknown): SaveState {
  switch (statusOf(error)) {
    case 401:
      return { status: "signed-out" };
    case 404:
      return { status: "error", message: "This list no longer exists." };
    case 409:
      return { status: "error", message: "You already have 3 saved lists. Delete one first." };
    case 429:
      return { status: "error", message: "You’ve saved several times in a row. Wait a minute and try again." };
  }
  log("Save failed", error);
  return { status: "error", message: "The list wasn’t saved. Try again in a few minutes." };
}

export async function saveList(draft: Draft): Promise<SaveState> {
  const details = readDetails(draft);
  if (typeof details === "string") return { status: "error", message: details };
  try {
    return { status: "saved", id: await accounts.createList(details) };
  } catch (error) {
    return saveProblem(error);
  }
}

export async function editList(id: string, form: FormData): Promise<SaveState> {
  const details = readDetails({
    name: String(form.get("name") ?? ""),
    items: [String(form.get("items") ?? "")],
    alerts: form.get("alerts") === "on",
  });
  if (typeof details === "string") return { status: "error", message: details };
  try {
    await accounts.updateList(id, details);
  } catch (error) {
    return saveProblem(error);
  }
  revalidatePath("/lists", "layout");
  return { status: "saved", id };
}

export async function markSeen(id: string, matches: number[]): Promise<void> {
  await accounts.markSeen(id, matches);
  revalidatePath("/lists", "layout");
}

export async function stopEmails(token: string): Promise<"stopped" | "wrong" | "failed"> {
  try {
    return (await accounts.stopAlerts(String(token))) ? "stopped" : "wrong";
  } catch (error) {
    log("Stopping emails failed", error);
    return "failed";
  }
}

export async function deleteList(id: string): Promise<void> {
  await accounts.deleteList(id);
  redirect("/lists");
}

export async function signOut(): Promise<void> {
  await accounts.endSession();
  redirect("/");
}

export async function deleteAccount(): Promise<void> {
  await accounts.deleteAccount();
  redirect("/");
}
