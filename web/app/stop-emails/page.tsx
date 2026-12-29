import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { accountsOn } from "@/lib/accounts";

import { StopEmails } from "./stop-emails";

export const metadata: Metadata = {
  title: "Stop alert emails: ShelfRecall",
  robots: { index: false },
  referrer: "no-referrer",
};
export const maxDuration = 120;

export default function Page() {
  if (!accountsOn) notFound();
  return (
    <main>
      <h1>Stop alert emails</h1>
      <StopEmails />
    </main>
  );
}
