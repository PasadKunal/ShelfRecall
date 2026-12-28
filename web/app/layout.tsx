import type { Metadata } from "next";
import { Public_Sans } from "next/font/google";
import Link from "next/link";
import type { ReactNode } from "react";

import { accountsOn } from "@/lib/accounts";

import "./globals.css";

const publicSans = Public_Sans({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "ShelfRecall: check a list for recalled products",
  description:
    "Paste a list of household goods, food or medicine and compare it with official U.S. recall notices. Free, and no account is needed.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body className={publicSans.className}>
        <header>
          <Link className="name" href="/">
            ShelfRecall
          </Link>
          {accountsOn && <Link href="/lists">Saved lists</Link>}
        </header>
        {children}
        <footer>
          <p>
            ShelfRecall is a free, open-source project. It isn’t run by a government agency.{" "}
            <a href="https://github.com/PasadKunal/ShelfRecall">See the code</a>.{" "}
            <Link href="/privacy">Privacy</Link>
          </p>
        </footer>
      </body>
    </html>
  );
}
