import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";

import { accountsOn } from "@/lib/accounts";
import { getSources } from "@/lib/api";
import { formatDate } from "@/lib/list";
import { longName } from "@/lib/sources";

import { Checker } from "./checker";
import { DataWarning } from "./data-warning";

// Long enough for a sleeping API server to wake up.
export const maxDuration = 120;

const NOT_COVERED = [
  { what: "Vehicles and tires", who: "NHTSA", url: "https://www.nhtsa.gov/recalls" },
  {
    what: "FDA recalls that weren’t announced to the public",
    who: "FDA’s enforcement reports",
    url: "https://www.accessdata.fda.gov/scripts/ires/index.cfm",
  },
];

async function Freshness() {
  await connection();
  try {
    const sources = await getSources();
    return (
      <>
        <DataWarning sources={sources} />
        <ul>
          {sources.map(({ source, recalls, last_updated }) => (
            <li key={source}>
              {recalls.toLocaleString("en-US")} notices from {longName(source)}. Last updated{" "}
              {formatDate(last_updated)}.
            </li>
          ))}
        </ul>
      </>
    );
  } catch {
    return <p>The recall data can’t be reached right now, so lists can’t be checked.</p>;
  }
}

export default function Page() {
  return (
    <main>
      <h1>Has anything on your shelf been recalled?</h1>
      <p className="intro">
        Paste a list or choose a spreadsheet of toys, car seats, furniture, appliances, food, medicine
        or cosmetics. We’ll compare it with official U.S. recall notices.
      </p>
      <Checker canSave={accountsOn} />
      <section className="coverage">
        <h2>What this checks</h2>
        <Suspense fallback={<p>Official recall notices from U.S. agencies.</p>}>
          <Freshness />
        </Suspense>
        <p>
          It misses some recalls. <Link href="/accuracy">See how accurate it is</Link>
        </p>
        <h3>Not covered yet</h3>
        <ul>
          {NOT_COVERED.map(({ what, who, url }) => (
            <li key={who}>
              {what}: <a href={url}>check with {who}</a>
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
