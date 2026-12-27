"use client";

import { useActionState, useEffect, useRef, useState } from "react";

import { MAX_ITEMS, parseList } from "@/lib/list";

import { checkList } from "./actions";
import { Results } from "./results";

const EXAMPLE = `grako stroller
dewalt saw blade DWA11080
wooden crib
pyrex measuring cup`;

export function Checker() {
  const [state, submit, pending] = useActionState(checkList, { status: "idle" });
  const [text, setText] = useState("");
  const [slow, setSlow] = useState(false);
  const heading = useRef<HTMLHeadingElement>(null);
  const count = parseList(text).length;

  // Take keyboard and screen reader users to the answers.
  useEffect(() => {
    if (state.status === "done") heading.current?.focus();
  }, [state]);

  useEffect(() => {
    if (!pending) return;
    const timer = setTimeout(() => setSlow(true), 5000);
    return () => {
      clearTimeout(timer);
      setSlow(false);
    };
  }, [pending]);

  return (
    <>
      <form action={submit} className="checker">
        <label htmlFor="items">Your items, one per line</label>
        <p id="hint" className="hint">
          Include the brand, and the model number if you can find it on the label.
        </p>
        <textarea
          id="items"
          name="items"
          rows={8}
          value={text}
          onChange={(event) => setText(event.target.value)}
          aria-describedby="hint count"
          spellCheck={false}
        />
        <div className="actions">
          <button type="submit" disabled={pending}>
            {pending ? "Checking…" : "Check my list"}
          </button>
          {text === "" && (
            <button type="button" className="quiet" onClick={() => setText(EXAMPLE)}>
              Use an example list
            </button>
          )}
          <span id="count" className={count > MAX_ITEMS ? "count over" : "count"}>
            {count} of {MAX_ITEMS} items
          </span>
        </div>
        <p className="hint">Your list isn’t saved.</p>
        <div role="status">
          {slow && <p>Still working. The first check of the day can take about a minute.</p>}
        </div>
        <div role="alert">
          {state.status === "error" && !pending && <p className="problem">{state.message}</p>}
        </div>
      </form>
      {state.status === "done" && (
        <Results response={state.response} headingRef={heading} stale={pending} />
      )}
    </>
  );
}
