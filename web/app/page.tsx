import { connection } from "next/server";
import { Suspense } from "react";

import { getSources } from "@/lib/api";
import { formatDate } from "@/lib/list";

import { Checker } from "./checker";

// Long enough for a sleeping API server to wake up.
export const maxDuration = 120;

const NOT_COVERED = [
  { what: "Vehicles, tires and most car seats", who: "NHTSA", url: "https://www.nhtsa.gov/recalls" },
  { what: "Meat, poultry and egg products", who: "USDA", url: "https://www.fsis.usda.gov/recalls" },
  {
    what: "Other food, medicine and cosmetics",
    who: "FDA",
    url: "https://www.fda.gov/safety/recalls-market-withdrawals-safety-alerts",
  },
];

async function Freshness() {
  await connection();
  try {
    const cpsc = (await getSources()).find((source) => source.source === "cpsc");
    if (!cpsc) return null;
    return (
      <p>
        We check {cpsc.recalls.toLocaleString("en-US")} recalls from the U.S. Consumer Product
        Safety Commission (CPSC), last updated {formatDate(cpsc.last_updated)}.
      </p>
    );
  } catch {
    return <p>The recall data can’t be reached right now, so lists can’t be checked.</p>;
  }
}

export default function Page() {
  return (
    <>
      <header>
        <p className="name">ShelfRecall</p>
      </header>
      <main>
        <h1>Has anything on your shelf been recalled?</h1>
        <p className="intro">
          Paste a list of toys, cribs, furniture, appliances or other household goods. We’ll compare
          it with official U.S. recall notices.
        </p>
        <Checker />
        <section className="coverage">
          <h2>What this checks</h2>
          <Suspense fallback={<p>Recalls from the U.S. Consumer Product Safety Commission (CPSC).</p>}>
            <Freshness />
          </Suspense>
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
      <footer>
        <p>
          ShelfRecall is a free, open-source project. It isn’t run by a government agency.{" "}
          <a href="https://github.com/PasadKunal/ShelfRecall">See the code</a>
        </p>
      </footer>
    </>
  );
}
