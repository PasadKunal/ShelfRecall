import type { Metadata } from "next";
import Link from "next/link";

import {
  BY_STYLE,
  CAUGHT,
  CAUGHT_BEFORE,
  CAUGHT_RANGE,
  FOOD,
  LIKELY_RIGHT,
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
      <h1>It finds about three in four recalled products</h1>
      <p className="intro">
        We typed in {CAUGHT.total} household products that really were recalled. ShelfRecall showed the right
        notice for {CAUGHT.hits} and missed {missed}. So “No match found” never means a product is
        safe.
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
        {CAUGHT_RANGE[0]}% to {CAUGHT_RANGE[1]}%. Our goal is 95%. The first version found{" "}
        {CAUGHT_BEFORE}.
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

      <h2>Meat, poultry and eggs</h2>
      <p>
        We tested these separately, and with fewer items. It found {FOOD.caught.hits} of{" "}
        {FOOD.caught.total} recalled products, so the true rate could be anywhere from about{" "}
        {FOOD.range[0]}% to {FOOD.range[1]}%. It also flagged {FOOD.similarFlagged.hits} of{" "}
        {FOOD.similarFlagged.total} similar products and {FOOD.everydayFlagged.hits} of{" "}
        {FOOD.everydayFlagged.total} ordinary items, such as bacon, that weren’t recalled. Compare the
        lot code and dates with the notice.
      </p>

      <h2>How far to trust these numbers</h2>
      <ul className="limits">
        <li>We wrote the test items ourselves. Real lists are messier, so results may be worse.</li>
        <li>
          An earlier try did badly on some of the household items, and we changed the matcher because of it.
          That makes this test less independent than we wanted. Only 94 of the unrelated items
          were kept aside until the end.
        </li>
        <li>
          Some notices only list their products in a separate file that we can’t read yet. Those are
          easier to miss.
        </li>
        <li>
          Other food, medicine, vehicles and most car seats aren’t covered at all.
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
