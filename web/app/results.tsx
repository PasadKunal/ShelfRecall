import type { ReactNode, RefObject } from "react";

import type { Answer, CheckResponse, Match, Result } from "@/lib/api";
import { formatDate } from "@/lib/list";
import { oldestUpdate, shortNames } from "@/lib/sources";

import { DataWarning } from "./data-warning";

const ORDER: Answer[] = ["Likely match", "Check this", "Need more detail", "No match found"];

const STYLE: Record<Answer, string> = {
  "Likely match": "likely",
  "Check this": "check",
  "Need more detail": "detail",
  "No match found": "none",
};

const ADVICE: Record<Answer, string> = {
  "Likely match": "Stop using it and read the official notice.",
  "Check this": "It could be one of these. Compare the label with the official notice.",
  "Need more detail": "",
  "No match found": "",
};

function MatchDetails({ match }: { match: Match }) {
  return (
    <li>
      <a href={match.url} target="_blank" rel="noreferrer">
        {match.title}
      </a>
      {match.new && <strong className="new"> New</strong>}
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
            : ADVICE[result.answer] || result.note}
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
  checkedAt,
  headingRef,
  stale = false,
  children,
}: {
  response: CheckResponse;
  /** For a saved list, which may have been checked before the last update. */
  checkedAt?: string;
  headingRef?: RefObject<HTMLHeadingElement | null>;
  stale?: boolean;
  /** Shown above the answers, because a long list pushes everything else far down. */
  children?: ReactNode;
}) {
  const { results, sources, notice } = response;
  const updated = oldestUpdate(sources);
  const asOf = checkedAt && Date.parse(checkedAt) < Date.parse(updated) ? checkedAt : updated;
  const searched = `${shortNames(sources)} recalls as of ${formatDate(asOf)}`;
  const count = (answer: Answer) => results.filter((r) => r.answer === answer).length;
  // New matches come first, then items to act on. Otherwise the typed order is kept.
  const rank = ({ answer, matches }: Result) =>
    matches.some((match) => match.new) ? -1 : ORDER.indexOf(answer);
  const sorted = results.toSorted((a, b) => rank(a) - rank(b));

  return (
    <section className="results" aria-labelledby="results-heading" aria-busy={stale}>
      <h2 id="results-heading" ref={headingRef} tabIndex={-1}>
        {count("Likely match")} likely, {count("Check this")} to check,{" "}
        {count("Need more detail") > 0 && `${count("Need more detail")} unclear, `}
        {count("No match found")} not found
      </h2>
      <DataWarning sources={sources} />
      <p className="notice">{notice}</p>
      {children}
      <ol>
        {sorted.map((result, index) => (
          <ResultRow key={index} result={result} searched={searched} />
        ))}
      </ol>
    </section>
  );
}
