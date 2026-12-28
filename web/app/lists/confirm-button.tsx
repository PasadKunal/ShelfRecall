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
        <button
          type="button"
          className="danger"
          autoFocus
          disabled={pending}
          onClick={() => start(action)}
        >
          {pending ? "Deleting…" : children}
        </button>
        <button type="button" className="quiet" onClick={() => setAsking(false)}>
          Keep it
        </button>
      </div>
    </div>
  );
}
