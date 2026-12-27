import type { Metadata } from "next";
import { Public_Sans } from "next/font/google";
import Link from "next/link";
import type { ReactNode } from "react";

import "./globals.css";

const publicSans = Public_Sans({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "ShelfRecall: check a list for recalled products",
  description:
    "Paste a list of household goods, meat, poultry or eggs and compare it with official U.S. recall notices. Free, with no account.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body className={publicSans.className}>
        <header>
          <Link className="name" href="/">
            ShelfRecall
          </Link>
        </header>
        {children}
        <footer>
          <p>
            ShelfRecall is a free, open-source project. It isn’t run by a government agency.{" "}
            <a href="https://github.com/PasadKunal/ShelfRecall">See the code</a>
          </p>
        </footer>
      </body>
    </html>
  );
}
