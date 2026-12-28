import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { accountsOn } from "@/lib/accounts";

import { FinishSignIn } from "./finish-sign-in";

export const metadata: Metadata = {
  title: "Sign in: ShelfRecall",
  robots: { index: false },
  referrer: "no-referrer",
};
export const maxDuration = 120;

export default function Page() {
  if (!accountsOn) notFound();
  return (
    <main>
      <h1>Sign in</h1>
      <FinishSignIn />
    </main>
  );
}
