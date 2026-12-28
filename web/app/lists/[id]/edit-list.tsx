"use client";

import Link from "next/link";
import { startTransition, useActionState } from "react";

import { editList, type SaveState } from "../../account-actions";
import { ListFields } from "../../list-fields";

type Props = { id: string; name: string; alerts: boolean; items: string[] };

export function EditList({ id, name, alerts, items }: Props) {
  const [state, submit, pending] = useActionState(
    (_: SaveState, form: FormData) => editList(id, form),
    { status: "idle" },
  );
  return (
    <details>
      <summary>Edit this list</summary>
      {/* onSubmit, because React empties a form after its action, even on an error. */}
      <form
        onSubmit={(event) => {
          event.preventDefault();
          const form = new FormData(event.currentTarget);
          startTransition(() => submit(form));
        }}
      >
        <ListFields name={name} alerts={alerts} />
        <label htmlFor="items">Items, one per line</label>
        <textarea id="items" name="items" rows={10} defaultValue={items.join("\n")} spellCheck={false} />
        <div className="actions">
          <button type="submit" disabled={pending}>
            {pending ? "Saving…" : "Save changes"}
          </button>
        </div>
        <div role="alert">
          {state.status === "error" && !pending && <p className="problem">{state.message}</p>}
          {state.status === "signed-out" && !pending && (
            <p className="problem">
              Your sign-in has ended. Copy your changes, then <Link href="/lists">sign in again</Link>.
            </p>
          )}
        </div>
      </form>
    </details>
  );
}
