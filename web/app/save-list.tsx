"use client";

import { useRouter } from "next/navigation";
import { startTransition, useActionState } from "react";

import { dropDraft, keepDraft, type Draft } from "@/lib/draft";

import { saveList, type SaveState } from "./account-actions";
import { ListFields } from "./list-fields";

export function SaveList({ items }: { items: string[] }) {
  const router = useRouter();
  const [state, submit, pending] = useActionState(
    async (_: SaveState, form: FormData): Promise<SaveState> => {
      const draft: Draft = {
        name: String(form.get("name")),
        items,
        alerts: form.get("alerts") === "on",
      };
      const answer = await saveList(draft);
      if (answer.status === "saved") {
        dropDraft(localStorage);
        router.push(`/lists/${answer.id}`);
      } else if (answer.status === "signed-out") {
        if (!keepDraft(draft, localStorage)) {
          return {
            status: "error",
            message: "Sign in under Saved lists first, then check and save this list.",
          };
        }
        router.push("/lists");
      }
      return answer;
    },
    { status: "idle" },
  );
  const leaving = state.status === "saved" || state.status === "signed-out";

  return (
    <section className="panel" aria-labelledby="save-heading">
      <h2 id="save-heading">Save this list</h2>
      <p>We’ll check it again every day and show you anything new.</p>
      {/* onSubmit, because React empties a form after its action, even on an error. */}
      <form
        onSubmit={(event) => {
          event.preventDefault();
          const form = new FormData(event.currentTarget);
          startTransition(() => submit(form));
        }}
      >
        <ListFields />
        <button type="submit" disabled={pending || leaving}>
          {pending || leaving ? "Saving…" : "Save this list"}
        </button>
        <div role="alert">
          {state.status === "error" && !pending && <p className="problem">{state.message}</p>}
        </div>
      </form>
    </section>
  );
}
