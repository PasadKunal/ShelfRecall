"use server";

import { headers } from "next/headers";

import { checkItems, TooManyRequests, type CheckResponse } from "@/lib/api";
import { findProblem, parseList } from "@/lib/list";

export type CheckState =
  | { status: "idle" }
  | { status: "error"; message: string }
  | { status: "done"; response: CheckResponse };

export async function checkList(_: CheckState, form: FormData): Promise<CheckState> {
  const items = parseList(String(form.get("items") ?? ""));
  const problem = findProblem(items);
  if (problem) return { status: "error", message: problem };
  try {
    // Set by the host. The API uses it to limit requests and doesn't store it.
    const visitor = (await headers()).get("x-real-ip") ?? "";
    return { status: "done", response: await checkItems(items, visitor) };
  } catch (error) {
    if (error instanceof TooManyRequests) {
      return {
        status: "error",
        message: "Nothing was checked, because you’ve sent several lists in a row. Wait a minute and try again.",
      };
    }
    // The list itself is never logged.
    console.error("Check failed:", error instanceof Error ? error.message : "unknown");
    return {
      status: "error",
      message: "Nothing was checked, because the recall data can't be reached. Try again in a few minutes.",
    };
  }
}
