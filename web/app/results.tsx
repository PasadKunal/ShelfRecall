import type { RefObject } from "react";

import type { Answer, CheckResponse, Match, Result } from "@/lib/api";
import { formatDate } from "@/lib/list";
import { oldestUpdate, shortNames } from "@/lib/sources";

const ORDER: Answer[] = ["Likely match", "Check this", "No match found"];

const STYLE: Record<Answer, string> = {
  "Likely match": "likely",
  "Check this": "check",
  "No match found": "none",
};

const ADVICE: Record<Answer, string> = {
  "Likely match": "Stop using it and read the official notice.",
  "Check this": "It could be one of these. Compare the label with the official notice.",
  "No match found": "",
};

function MatchDetails({ match }: { match: Match }) {
  return (
    <li>
      <a href={match.url} target="_blank" rel="noreferrer">
        {match.title}
      </a>
      <p className="meta">
        {formatDate(match.recall_date)}. {match.reasons.join(". ")}.
      </p>
    </li>
  );
}

function ResultRow({ result, searched }: { result: Result; searched: string }) {
  const [first, ...others] = result.matches;
  return (
    <li className="result">
      <span className={`tag ${STYLE[result.answer]}`}>{result.answer}</span>
      <div>
        <h3>{result.item}</h3>
        <p>
          {result.answer === "No match found"
            ? `Nothing found in ${searched}. ${result.note}`
            : ADVICE[result.answer]}
        </p>
        {first && (
          <ul className="matches">
            <MatchDetails match={first} />
          </ul>
        )}
        {others.length > 0 && (
          <details>
            <summary>
              {others.length} more possible {others.length === 1 ? "recall" : "recalls"}
            </summary>
            <ul className="matches">
              {others.map((match) => (
                <MatchDetails key={match.recall_number} match={match} />
              ))}
            </ul>
          </details>
        )}
      </div>
    </li>
  );
}

export function Results({
  response,
  headingRef,
  stale,
}: {
  response: CheckResponse;
  headingRef: RefObject<HTMLHeadingElement | null>;
  stale: boolean;
}) {
  const { results, sources, notice } = response;
  const searched = `${shortNames(sources)} recalls as of ${formatDate(oldestUpdate(sources))}`;
  const count = (answer: Answer) => results.filter((r) => r.answer === answer).length;
  // Items to act on come first. Otherwise the typed order is kept.
  const sorted = results.toSorted((a, b) => ORDER.indexOf(a.answer) - ORDER.indexOf(b.answer));

  return (
    <section className="results" aria-labelledby="results-heading" aria-busy={stale}>
      <h2 id="results-heading" ref={headingRef} tabIndex={-1}>
        {count("Likely match")} likely, {count("Check this")} to check,{" "}
        {count("No match found")} not found
      </h2>
      <p className="notice">{notice}</p>
      <ol>
        {sorted.map((result, index) => (
          <ResultRow key={index} result={result} searched={searched} />
        ))}
      </ol>
    </section>
  );
}
