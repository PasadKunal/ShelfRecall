"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";

import { dropDraft } from "@/lib/draft";

import { saveList } from "../account-actions";
import { useDraft } from "../use-draft";

/** A list that couldn't be saved while signing in, for example because of the limit. */
export function WaitingDraft() {
  const router = useRouter();
  const draft = useDraft();
  const [problem, setProblem] = useState("");
  const [discarded, setDiscarded] = useState(false);
  const [pending, start] = useTransition();
  if (!draft || discarded) return null;

  const save = () =>
    start(async () => {
      const answer = await saveList(draft);
      if (answer.status === "saved") {
        dropDraft(localStorage);
        router.push(`/lists/${answer.id}`);
      } else {
        setProblem(answer.status === "error" ? answer.message : "Sign in again to save it.");
      }
    });

  return (
    <section className="panel">
      <h2>“{draft.name}” isn’t saved yet</h2>
      <p>
        {draft.items.length.toLocaleString("en-US")} {draft.items.length === 1 ? "item" : "items"}
      </p>
      <div className="actions">
        <button type="button" onClick={save} disabled={pending}>
          {pending ? "Saving…" : "Save it"}
        </button>
        <button
          type="button"
          className="quiet"
          onClick={() => {
            dropDraft(localStorage);
            setDiscarded(true);
          }}
        >
          Discard it
        </button>
      </div>
      <div role="alert">{problem && !pending && <p className="problem">{problem}</p>}</div>
    </section>
  );
}
