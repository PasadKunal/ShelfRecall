"use client";

import { useState, useTransition } from "react";

/** Asks before doing something that can't be undone. */
export function ConfirmButton({
  action,
  question,
  children,
}: {
  action: () => Promise<void>;
  question: string;
  children: string;
}) {
  const [asking, setAsking] = useState(false);
  const [pending, start] = useTransition();
  if (!asking) {
    return (
      <button type="button" className="quiet" onClick={() => setAsking(true)}>
        {children}
      </button>
    );
  }
  return (
    <div className="confirm" role="group" aria-label={question}>
      <p>{question}</p>
      <div className="actions">
        {/* First and focused, so pressing Enter twice keeps it. */}
        <button type="button" autoFocus disabled={pending} onClick={() => setAsking(false)}>
          Keep it
        </button>
        <button
          type="button"
          className="danger"
          disabled={pending}
          onClick={(event) => {
            // The second half of a double-click on the first button isn't an answer.
            if (event.detail < 2) start(action);
          }}
        >
          {pending ? "Deleting…" : children}
        </button>
      </div>
    </div>
  );
}
