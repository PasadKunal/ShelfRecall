import type { Metadata } from "next";
import Link from "next/link";

import {
  ASKED,
  BY_STYLE,
  CAUGHT,
  CAUGHT_OLD_TEST,
  CAUGHT_RANGE,
  LIKELY_RIGHT,
  OTHER_SETS,
  percent,
  SIMILAR_FLAGGED,
  TESTED,
  UNRELATED_FLAGGED,
} from "@/lib/accuracy";
import { formatDate } from "@/lib/list";

export const metadata: Metadata = {
  title: "How accurate is ShelfRecall?",
  description: "What ShelfRecall finds, what it misses and how we tested it.",
};

const REPO = "https://github.com/PasadKunal/ShelfRecall/blob/main";
const missed = CAUGHT.total - CAUGHT.hits;

const FLAGS = [
  {
    score: LIKELY_RIGHT,
    text: "“Likely match” answers pointed to the right recall. Our goal is 90%, and this is too few answers to be sure of the rate.",
  },
  {
    score: SIMILAR_FLAGGED,
    text: "similar products were flagged even though we found no recall for them. This is why you should compare the label with the notice.",
  },
  {
    score: UNRELATED_FLAGGED,
    text: "unrelated items, such as food and clothes, were flagged.",
  },
];

export default function AccuracyPage() {
  return (
    <main className="accuracy">
      <h1>It finds about seven in ten recalled products</h1>
      <p className="intro">
        We typed in {CAUGHT.total} household products that really were recalled. ShelfRecall showed the right
        notice for {CAUGHT.hits} and missed {missed}. For {ASKED.hits} of those it said “Need more
        detail”, and for the other {ASKED.total - ASKED.hits} “No match found”. So “No match found”
        never means a product is safe.
      </p>

      <figure>
        <div
          className="shelves"
          role="img"
          aria-label={`${CAUGHT.hits} of ${CAUGHT.total} recalled products found, ${missed} missed`}
        >
          {Array.from({ length: CAUGHT.total }, (_, index) => (
            <i key={index} className={index < CAUGHT.hits ? "found" : undefined} />
          ))}
        </div>
        <figcaption>
          <span>
            <i className="found" /> {CAUGHT.hits} found
          </span>
          <span>
            <i /> {missed} missed
          </span>
        </figcaption>
      </figure>
      <p>
        With only {CAUGHT.total} products, the true rate could be anywhere from about{" "}
        {CAUGHT_RANGE[0]}% to {CAUGHT_RANGE[1]}%. Our goal is 95%. An older test gave{" "}
        {CAUGHT_OLD_TEST.hits} of {CAUGHT_OLD_TEST.total}, but we had used it many times, so we wrote
        a new one.
      </p>

      <h2>Typing the brand helps most</h2>
      <p>Recalled products found, by what was typed:</p>
      <ul className="bars">
        {BY_STYLE.map(({ label, score }) => (
          <li key={label}>
            <span>{label}</span>
            <span className="bar" aria-hidden="true">
              <span style={{ width: `${percent(score)}%` }} />
            </span>
            <span>
              {score.hits} of {score.total}
            </span>
          </li>
        ))}
      </ul>

      <h2>When it flags something</h2>
      <ul className="flags">
        {FLAGS.map(({ score, text }) => (
          <li key={text}>
            <strong>
              {score.hits} of {score.total}
            </strong>
            <span>{text}</span>
          </li>
        ))}
      </ul>

      <h2>Food, medicine, cosmetics and car seats</h2>
      <p>We tested these separately, with fewer items.</p>
      {OTHER_SETS.map(({ label, caught, range, similar, everyday }) => (
        <div key={label}>
          <h3>{label}</h3>
          <p>
            Found {caught.hits} of {caught.total} recalled products. The true rate could be anywhere
            from about {range[0]}% to {range[1]}%. Also flagged {similar.hits} of {similar.total}{" "}
            similar products and {everyday.hits} of {everyday.total} ordinary items that weren’t
            recalled.
          </p>
        </div>
      ))}

      <h2>How far to trust these numbers</h2>
      <ul className="limits">
        <li>We wrote the test items ourselves. Real lists are messier, so results may be worse.</li>
        <li>
          The household items are new and were only scored once. But we knew how the matcher works
          and had the notices in front of us when we wrote them. The meat, poultry and egg items had
          been scored several times before.
        </li>
        <li>
          Some notices only list their products in a separate file that we can’t read yet. Those are
          easier to miss.
        </li>
        <li>
          FDA only announces some of its recalls to the public, and we only have those. Vehicles and
          tires aren’t covered at all.
        </li>
      </ul>
      <p>
        Tested on {formatDate(TESTED)}. Read <a href={`${REPO}/eval/results.md`}>all the scores</a>{" "}
        or <a href={`${REPO}/eval/README.md`}>how the test was made</a>.
      </p>
      <p className="back">
        <Link href="/">Check a list</Link>
      </p>
    </main>
  );
}
