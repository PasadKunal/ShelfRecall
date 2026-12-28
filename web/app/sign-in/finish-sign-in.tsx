"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, useTransition } from "react";

import { dropDraft } from "@/lib/draft";

import { signIn } from "../account-actions";
import { useDraft } from "../use-draft";

/**
 * Signing in takes a click, because some mail programs open every link to scan it.
 * That would use up the link before its owner could.
 */
export function FinishSignIn() {
  const router = useRouter();
  const draft = useDraft();
  const [token, setToken] = useState<string | null>(null);
  const [problem, setProblem] = useState("");
  const [pending, start] = useTransition();
  useEffect(() => setToken(location.hash.slice(1)), []);

  if (token === null) return null;
  if (!token || problem) {
    return (
      <>
        <p className="intro" role="alert">
          {problem || "This link is incomplete. Open it from the email again."}
        </p>
        <p className="intro">
          <Link href="/lists">Get a new link</Link>
        </p>
      </>
    );
  }
  const finish = () =>
    start(async () => {
      const answer = await signIn(token, draft);
      if (answer.status === "saved") {
        dropDraft(localStorage);
        router.replace(`/lists/${answer.id}`);
      } else if (answer.status === "error" && !answer.signedIn) {
        setProblem(answer.message);
      } else {
        // Signed in. If the list couldn't be saved, it is offered again there.
        router.replace("/lists");
      }
    });
  return (
    <>
      <p className="intro">
        {draft
          ? `This signs you in for 30 days and saves “${draft.name}”.`
          : "This signs you in for 30 days."}
      </p>
      <div className="actions">
        <button type="button" onClick={finish} disabled={pending}>
          {pending ? "Signing in…" : draft ? "Sign in and save my list" : "Sign in"}
        </button>
      </div>
    </>
  );
}
