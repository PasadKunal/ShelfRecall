"use client";

import Link from "next/link";
import { useEffect, useState, useTransition } from "react";

import { stopEmails } from "../account-actions";

/** Takes a click, because some mail programs open every link to scan it. */
export function StopEmails() {
  const [token, setToken] = useState<string | null>(null);
  const [answer, setAnswer] = useState<Awaited<ReturnType<typeof stopEmails>> | null>(null);
  const [pending, start] = useTransition();
  useEffect(() => setToken(location.hash.slice(1)), []);

  if (token === null) return null;
  if (answer === "stopped") {
    return (
      <p className="intro" role="status">
        Alert emails are off for all your lists. The lists are still checked every day, and new
        matches are shown in <Link href="/lists">Saved lists</Link>.
      </p>
    );
  }
  if (!token || answer === "wrong") {
    return (
      <p className="intro" role="alert">
        This link doesn’t work. Open it from the email again, or untick the box when you edit a list
        in <Link href="/lists">Saved lists</Link>.
      </p>
    );
  }
  return (
    <>
      <p className="intro">This turns off alert emails for all your lists. The lists are kept.</p>
      <div className="actions">
        <button
          type="button"
          disabled={pending}
          onClick={() => start(async () => setAnswer(await stopEmails(token)))}
        >
          {pending ? "Stopping…" : "Stop the emails"}
        </button>
      </div>
      <div role="alert">
        {answer === "failed" && !pending && (
          <p className="problem">That didn’t work. Try again in a few minutes.</p>
        )}
      </div>
    </>
  );
}
