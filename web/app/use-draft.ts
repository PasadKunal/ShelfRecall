"use client";

import { useEffect, useState } from "react";

import { readDraft, type Draft } from "@/lib/draft";

/** The list waiting to be saved. Null on the server and on the first render. */
export function useDraft(): Draft | null {
  const [draft, setDraft] = useState<Draft | null>(null);
  useEffect(() => setDraft(readDraft(localStorage)), []);
  return draft;
}
