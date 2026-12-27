"use server";

import { checkItems, type CheckResponse } from "@/lib/api";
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
    return { status: "done", response: await checkItems(items) };
  } catch (error) {
    // The list itself is never logged.
    console.error("Check failed:", error instanceof Error ? error.message : "unknown");
    return {
      status: "error",
      message: "Nothing was checked, because the recall data can't be reached. Try again in a few minutes.",
    };
  }
}
