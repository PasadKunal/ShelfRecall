"use client";

export default function ListsError({ reset }: { reset: () => void }) {
  return (
    <main>
      <h1>Your lists can’t be reached</h1>
      <p className="intro">They are still saved. Try again in a few minutes.</p>
      <div className="actions">
        <button type="button" onClick={reset}>
          Try again
        </button>
      </div>
    </main>
  );
}
