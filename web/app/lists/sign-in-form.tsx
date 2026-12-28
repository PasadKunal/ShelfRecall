"use client";

import Link from "next/link";
import { useActionState } from "react";

import { sendLink, type LinkState } from "../account-actions";
import { useDraft } from "../use-draft";

export function SignInForm() {
  const [state, submit, pending] = useActionState(
    (_: LinkState, form: FormData) => sendLink(form),
    { status: "idle" },
  );
  const draft = useDraft();

  if (state.status === "sent") {
    return (
      <div role="status">
        <p className="intro">
          <strong>Check your email.</strong> We sent a link to {state.email}. It works once, for 15
          minutes. If you don’t see it, look in your spam folder.
        </p>
        {draft && (
          <p className="intro">
            Open the link in this browser. “{draft.name}” is waiting here and will be saved when you
            sign in.
          </p>
        )}
      </div>
    );
  }
  return (
    <>
      <p className="intro">
        {draft
          ? `Enter your email to save “${draft.name}”. We’ll send you a link to sign in, so there’s no password.`
          : "Save a list and we’ll check it every day. Enter your email and we’ll send you a link to sign in, so there’s no password."}
      </p>
      <form action={submit} className="sign-in">
        <label htmlFor="email">Email</label>
        <input id="email" name="email" type="email" required maxLength={254} autoComplete="email" />
        <button type="submit" disabled={pending}>
          {pending ? "Sending…" : "Email me a link"}
        </button>
        <div role="alert">
          {state.status === "error" && !pending && <p className="problem">{state.message}</p>}
        </div>
      </form>
      <p className="hint">
        <Link href="/privacy">What we store and how to delete it</Link>
      </p>
    </>
  );
}
