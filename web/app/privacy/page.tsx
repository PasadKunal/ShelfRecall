import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = { title: "Privacy: ShelfRecall" };

export default function Page() {
  return (
    <main className="accuracy">
      <h1>What we store</h1>

      <h2>When you check a list</h2>
      <p>
        Nothing. Your items are sent to our server, compared with recall notices and forgotten. A
        spreadsheet is read by your own browser, and only the lines you see on the page are sent.
      </p>
      <p>
        To stop anyone from sending too many lists, our server keeps your internet address in memory.
        It is never saved, and is gone when the server restarts.
      </p>

      <h2>When you save a list</h2>
      <ul className="limits">
        <li>Your email address, to sign you in.</li>
        <li>The list’s name, its items and the recalls that match them.</li>
        <li>
          Whether you want emails about new matches. We only send them if you tick the box, and
          every email has a link to stop them.
        </li>
        <li>One cookie that keeps you signed in for 30 days.</li>
      </ul>
      <p>
        If you ask for a sign-in link and never use it, your address is deleted about a day later.
        While you wait for the link, your list is kept in your browser, not by us, for up to a day.
      </p>

      <h2>Deleting it</h2>
      <p>
        You can delete one list, or your account and everything in it, from{" "}
        <Link href="/lists">Saved lists</Link>. It is removed from our database right away. The
        database company’s backups can keep a copy for a short time after that.
      </p>

      <h2>Who else handles it</h2>
      <p>
        We don’t sell or share your data, and there are no ads or trackers. The site runs on services
        from Vercel, Render and Neon, which keep short technical logs of visits, like most hosts.
        Emails are sent through Gmail. An alert email names the items it is about, and a copy stays in
        our mailbox.
      </p>
      <p>
        ShelfRecall is a student project, so please don’t put private information such as people’s
        names in a list.
      </p>
      <p className="back">
        <Link href="/">Check a list</Link>
      </p>
    </main>
  );
}
